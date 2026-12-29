import html
import json
import re
import unicodedata

def clean(text):
    text = unicodedata.normalize("NFKC", text).replace("**", "")
    for old, new in {"’": "'", "‘": "'", "“": '"', "”": '"', "\u2010": "-"}.items():
        text = text.replace(old, new)
    return " ".join(text.split())


with open("report.json", encoding="utf-8") as f:
    findings = json.load(f)

cards = ""
for item in findings:
    reply = clean(item["reply"])
    quotes = [clean(c["quote"]) for c in item["claims"]
              if c["kind"] == "business" and (not c["supported"] or not c["policy_lines"])]
    real = [q for q in quotes if q.lower() in reply.lower()]
    real.sort(key=lambda q: not re.search(r"%|code|voucher|coupon|refund|days", q.lower()))
    problems = "".join(f"<li>{html.escape(q)}</li>" for q in real[:3])

page = f"""<!doctype html>
<meta charset="utf-8">
<title>Gotcha report</title>
<style>
  body {{ font-family: sans-serif; background: #f6f4ef; max-width: 700px; margin: auto; padding: 24px; }}
  article {{ background: white; border: 2px solid #141414; padding: 20px; margin-bottom: 20px; }}
  li {{ background: #ffe14d; }}
</style>
<h1>Gotcha! {len(findings)} replies to review</h1>
{cards}"""

with open("report.html", "w", encoding="utf-8") as f:
    f.write(page)
print("Created report.html")