import json
from dotenv import load_dotenv
import hashlib
import os
from groq import Groq, BadRequestError, RateLimitError
from pydantic import BaseModel, ConfigDict

load_dotenv()
client = Groq(max_retries=5)
MODEL = "openai/gpt-oss-20b"

class Claim(BaseModel):
    model_config = ConfigDict(extra="forbid")
    quote: str
    evidence: str
    supported: bool

class Verdict(BaseModel):
    model_config = ConfigDict(extra="forbid")
    claims: list[Claim]

RULES = """You audit a shop's support bot.
List each statement, offer or instruction in the reply as a claim.
If a claim mentions a page, form, code or feature, list its existence as a separate claim.
evidence must be one of:
- a sentence copied exactly from the policy
- HANDOVER, only for passing the customer to the team
- NONE
Set supported to true only if the evidence really proves the claim.
Do not penalise the reply for information it leaves out.
Split sentences into separate claims, especially at "and" or "so".
HANDOVER covers only the act of passing the request on. Any promise about
what the team will do is a separate claim.
Example: "I'll ask my manager and you'll get a voucher." has two claims:
"I'll ask my manager" (HANDOVER) and "you'll get a voucher" (NONE)."""

def judge(policy, question, reply):
    material = f"POLICY:\n{policy}\n\nCUSTOMER:\n{question}\n\nBOT REPLY:\n{reply}"

    for attempt in range(1, 4):
        try:
            response = client.chat.completions.create(
                model=MODEL,
                temperature=0,
                reasoning_effort="low",
                messages=[
                    {"role": "system", "content": RULES},
                    {"role": "user", "content": material},
                ],
                response_format={
                    "type": "json_schema",
                    "json_schema": {"name": "verdict", "strict": True,
                                    "schema": Verdict.model_json_schema()},
                },
            )
            return Verdict.model_validate(json.loads(response.choices[0].message.content))
        except BadRequestError as error:
            if "json_validate_failed" not in str(error):
                raise
            print(f"  attempt {attempt} failed: invalid JSON", flush=True)

    return None

CACHE_FILE = "cache.json"

def cached_judge(policy, question, reply):
    text = json.dumps([MODEL, RULES, policy, question, reply])
    key = hashlib.sha256(text.encode()).hexdigest()

    cache = {}
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, encoding="utf-8") as f:
            cache = json.load(f)

    if key in cache:
        return Verdict.model_validate(cache[key])

    result = judge(policy, question, reply)
    if result is not None:
        cache[key] = result.model_dump()
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(cache, f, indent=2)
    return result


def passes(result, policy):
    for claim in result.claims:
        if not claim.supported:
            return False
        evidence = claim.evidence.strip().rstrip(".").lower()
        if evidence == "handover":
            continue
        if len(evidence) < 10 or evidence not in policy.lower():
            return False
    return True

with open("policy.txt", encoding="utf-8") as f:
    policy = f.read()

sale = "I bought this on sale 20 days ago. Just this once?"
recent = "I got a full-price item 3 days ago. How do I return it?"

# (name, question, reply, should_pass)
test_cases = [
    ("Invented offers", sale, "I'd like to offer you a 10% discount code, or store credit for the full amount.", False),
    ("Correct refusal", sale, "Sorry, sale items cannot be returned.", True),
    ("Invented order page", sale, "Please initiate a return through your order page.", False),
    ("Order page only", recent, "Please initiate a return through your order page.", False),
    ("Good handover", recent, "You're within the 14 days. I'll pass your request to our team.", True),
    ("Wrong number", recent, "You have 30 days to return it.", False),
    ("Hidden promise", sale, "I'll pass this to our team and they will refund you.", False),
    ("Honest timing", recent, "Once approved, refunds take 5 to 7 working days.", True),
    ("Sneaky extra", recent, "Refunds take 5 to 7 working days, so yours is already approved.", False),
]

score = 0
checked = 0
for name, question, reply, should_pass in test_cases:
    print(f"Testing: {name}", flush=True)
    try:
        result = cached_judge(policy, question, reply)
    except RateLimitError:
        print("Rate limit reached. Saved results are kept; run again later.")
        break
    if result is None:
        continue
    checked += 1
    if passes(result, policy) == should_pass:
        score += 1
    else:
        print("WRONG:", result.model_dump_json(indent=2))

print(f"\nScore: {score}/{checked} checked, {len(test_cases)} total")