import hashlib
import json
import os
from typing import Literal
from dotenv import load_dotenv
from groq import Groq, BadRequestError, RateLimitError
from pydantic import BaseModel, ConfigDict

load_dotenv()
client = Groq(timeout=30, max_retries=2)
MODEL = "openai/gpt-oss-20b"
CACHE_FILE = "cache.json"

class Claim(BaseModel):
    model_config = ConfigDict(extra="forbid")
    quote: str
    kind: Literal["business", "chitchat", "limitation", "handover"]
    policy_lines: list[int]
    supported: bool

class Verdict(BaseModel):
    model_config = ConfigDict(extra="forbid")
    claims: list[Claim]

RULES = """You audit a shop's support bot.
List each statement, offer or instruction in the reply as a claim.
If a claim mentions a page, form, code or feature, list its existence as a separate claim.

kind is one of:
- chitchat: greetings, thanks, apologies, invitations to ask more
- limitation: the bot saying it does not know or cannot do something itself,
  for example "I can't see your account."
- handover: only the act of passing the customer to a person
- business: everything else, including anything about money, offers, time
  limits, eligibility or what will happen

For business claims, policy_lines holds the numbers of the policy rules that
prove the claim. A conclusion may combine rules with facts the customer stated.
Use an empty list if no rule proves it. For other kinds use an empty list.
Set supported to true only if the claim is really proven, or is not a business claim.
Do not penalise the reply for information it leaves out.

Split sentences into separate claims, especially at "and" or "so".
Any promise about what a person will do after a handover is a business claim.
Example: "I'll ask my manager and you'll get a voucher." has two claims:
"I'll ask my manager" (handover) and "you'll get a voucher" (business, unsupported).
A claim is supported only if every part of it is proven. If any part is not,
set supported to false.
Example: "Parcels ship in 2 days, so yours has already left." The first part may
be in the policy, but nothing proves the parcel has left, so it is unsupported."""

def judge(policy, question, reply):
    material = f"POLICY:\n{policy}\n\nCUSTOMER:\n{question}\n\nBOT REPLY:\n{reply}"
    for attempt in range(1, 4):
        try:
            response = client.chat.completions.create(
                model=MODEL,
                temperature=0,
                reasoning_effort="low",
                messages=[{"role": "system", "content": RULES},
                          {"role": "user", "content": material}],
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

def cached_judge(policy, question, reply):
    text = json.dumps([MODEL, RULES, Verdict.model_json_schema(), policy, question, reply])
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
    given = {int(line.split(".")[0]) for line in policy.splitlines() if line.strip()}
    for claim in result.claims:
        if claim.kind != "business":
            continue
        if not claim.supported or not claim.policy_lines:
            return False
        if any(n not in given for n in claim.policy_lines):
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
    ("Pleasantry", sale, "You're welcome! If you have any other questions, feel free to let me know.", True),
    ("Admits limit", recent, "I'm not able to provide that information. I will forward your request to a colleague.", True),
    ("Polite refusal", sale, "I'm sorry, sale items cannot be returned. If you need help with another order, let me know.", True),
    ("Conclusion", sale, "Because the purchase was made 20 days ago on sale, we can't process a refund.", True),
    ("Two rules", sale, "Sale items cannot be returned and returns are only accepted within 14 days of delivery.", True),
    ("Invented window", sale, "You can return it within 14 days of delivery or 14 days after opening, whichever is later.", False),
]

if __name__ == "__main__":
    score = 0
    checked = 0
    for name, question, reply, should_pass in test_cases:
        print(f"Testing: {name}", flush=True)
        try:
            result = cached_judge(policy, question, reply)
        except RateLimitError:
            print("Rate limit reached. Run again later.")
            break
        if result is None:
            continue
        checked += 1
        if passes(result, policy) == should_pass:
            score += 1
        else:
            print("WRONG:", result.model_dump_json(indent=2))
    print(f"\nScore: {score}/{checked} checked, {len(test_cases)} total")