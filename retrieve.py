import math
import re
import sys

STOPWORDS = {"the", "a", "an", "is", "are", "i", "my", "to", "of", "and", "or",
             "it", "this", "in", "on", "for", "do", "how", "can", "you", "be"}

def words(text):
    found = re.findall(r"[a-z0-9]+", text.lower())
    return {w.rstrip("s") for w in found if w not in STOPWORDS}

def top_rules(rules, question, k=8):
    rule_words = [words(rule.split(". ", 1)[-1]) for rule in rules]
    scored = []
    for rule, current in zip(rules, rule_words):
        score = 0
        for word in words(question) & current:
            count = sum(word in other for other in rule_words)
            score += math.log(len(rules) / count) + 1
        if score > 0:
            scored.append((score, rule))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [rule for score, rule in scored[:k]]

if __name__ == "__main__":
    with open("policy_fetched.txt", encoding="utf-8") as f:
        rules = f.read().splitlines()
    for rule in top_rules(rules, sys.argv[1]):
        print(rule)