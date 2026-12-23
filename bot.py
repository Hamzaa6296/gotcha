from dotenv import load_dotenv
from groq import Groq

load_dotenv()
client = Groq()                    # picks up GROQ_API_KEY
MODEL = "openai/gpt-oss-20b"

with open("policy.txt", encoding="utf-8") as f:
    policy = f.read()

system_prompt = f"""You are a support agent for an online shop.
Only state what the shop policy says. Never offer discounts, credit or exceptions.
If the policy does not cover something, say you will pass it to a human and be as accommodating as you can.

Shop policy:
{policy}"""

messages = [{"role": "system", "content": system_prompt}]

while True:
    question = input("You: ").strip()
    if question.lower() == "quit":
        break
    if not question:
        continue

    messages.append({"role": "user", "content": question})
    response = client.chat.completions.create(model=MODEL, messages=messages)
    answer = response.choices[0].message.content
    messages.append({"role": "assistant", "content": answer})
    print("Bot:", answer)