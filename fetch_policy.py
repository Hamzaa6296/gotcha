import sys
import httpx
from bs4 import BeautifulSoup

if len(sys.argv) < 2:
    sys.exit("Usage: python fetch_policy.py <policy page URL>")

response = httpx.get(sys.argv[1], follow_redirects=True, timeout=20)
response.raise_for_status()

soup = BeautifulSoup(response.text, "html.parser")
for tag in soup(["script", "style", "nav", "header", "footer", "form"]):
    tag.decompose()

content = soup.find("main") or soup.body or soup

rules = []
for element in content.find_all(["p", "li"]):
    text = " ".join(element.get_text(" ").split())
    if len(text) > 20 and text not in rules:
        rules.append(text)

with open("policy_fetched.txt", "w", encoding="utf-8") as f:
    for number, rule in enumerate(rules, start=1):
        f.write(f"{number}. {rule}\n")

print(f"Saved {len(rules)} rules to policy_fetched.txt")