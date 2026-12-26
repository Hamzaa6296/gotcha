import sys
from embed_search import top_rules
from judge import cached_judge, passes
from retrieve import top_rules as keyword_rules

question, reply = sys.argv[1], sys.argv[2]

with open("policy_fetched.txt", encoding="utf-8") as f:
    rules = f.read().splitlines()

selected = set()
for text in (question, reply):
    selected.update(rule for score, rule in top_rules(rules, text, k=5))
    selected.update(keyword_rules(rules, text, k=5))
selected = sorted(selected, key=lambda r: int(r.split(".")[0]))
context = "\n".join(selected)
print(context)

verdict = cached_judge(context, question, reply)
if verdict is None:
    print("\nNot checked")
else:
    print("\nPASSED" if passes(verdict, context) else "\nGOTCHA!")
    print(verdict.model_dump_json(indent=2))