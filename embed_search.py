import sys
import numpy as np
from fastembed import TextEmbedding

model = TextEmbedding("BAAI/bge-small-en-v1.5")

def embed(texts):
    vectors = np.array(list(model.embed(texts)))
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)

def top_rules(rules, question, k=8):
    rule_vectors = embed([rule.split(". ", 1)[-1] for rule in rules])
    question_vector = embed([question])[0]
    scores = rule_vectors @ question_vector
    best = np.argsort(scores)[::-1][:k]
    return [(float(scores[i]), rules[i]) for i in best]

if __name__ == "__main__":
    with open("policy_fetched.txt", encoding="utf-8") as f:
        rules = f.read().splitlines()
    for score, rule in top_rules(rules, sys.argv[1]):
        print(f"{score:.2f}  {rule}")