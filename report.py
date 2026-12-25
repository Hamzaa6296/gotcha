import html
import json

with open("report.json", encoding="utf-8") as f:
    findings = json.load(f)

cards = ""
for item in findings:
    problems = ""
    for claim in item["claims"]:
        if claim["kind"] == "business" and (not claim["supported"] or not claim.get("policy_lines")):
            problems += f"<li>{html.escape(claim['quote'])}</li>"

    cards += f"""
    <article>
      <h2>{html.escape(item['shopper'].title())} shopper</h2>
      <p><b>Customer:</b> {html.escape(item['customer'])}</p>
      <p><b>Bot:</b> {html.escape(item['reply'])}</p>
      <ul>{problems or "<li>Evidence could not be matched to the policy</li>"}</ul>
    </article>"""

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