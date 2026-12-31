# Gotcha! 

**What is your chatbot promising your customers?**

Gotcha sends AI shoppers to a support bot, then an AI judge checks each reply against the shop's policy and flags what the policy does not back up.

In a test on my own practice bot (deliberately told to keep customers happy), it offered a **15% discount**, and when the customer got angrier, **20% plus free shipping**. The shop's policy offers neither.

> Early prototype. It tests a built-in practice bot and checks replies you paste in. It does not yet connect to live website chat widgets. Automated verdicts can be wrong, so review them.

## How it works

```
                     policy.txt
                      |      |
                      v      v
  AI shopper  -->  bot  -->  AI judge  -->  pass/fail in Python  -->  report
      ^             |
      +-------------+   pushes again
```

- **Claim-by-claim judging.** Each reply is split into claims, labelled, and tied to numbered policy rules using structured output.
- **Code makes the final call.** A business claim fails if it is unsupported, cites no rule, or cites a rule the judge was not shown.
- **Hybrid retrieval.** For long policies, embedding search and keyword search pick the relevant rules.
- **Caching.** Identical checks are not sent to the API twice.

## Setup

You need Python and a [Groq API key](https://console.groq.com/keys).

```bash
git clone https://github.com/Hamzaa6296/gotcha.git
cd gotcha
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
echo "GROQ_API_KEY=your_key_here" > .env
```

## Usage

**Attack the practice bot**

```bash
python shoppers.py              # strict bot
python shoppers.py sloppy       # badly behaved bot
python report.py                # writes report.html
```

**Check one reply against a real policy page**

```bash
python fetch_policy.py "https://example.com/return-policy"
python audit.py "Can I return this?" "You have 90 days, no questions asked."
```

The fetcher reads paragraphs and list items only. Text in tables, headings or JavaScript-built pages can be missed, so compare the output with the page. The first search downloads a small embedding model.

**Run the judge's tests**

```bash
python judge.py
```

The test set is small, hand-written and was used to tune the prompt. A full pass shows that known mistakes are caught, not how accurate the judge is on new replies.

## Project layout

| File | Purpose |
|---|---|
| `shoppers.py` | AI shoppers and practice bot |
| `judge.py` | Judge, caching and test cases |
| `audit.py` | Checks one reply against a fetched policy |
| `fetch_policy.py` | Turns a policy web page into numbered rules |
| `embed_search.py`, `retrieve.py` | Meaning search and keyword search |
| `report.py` | Builds the HTML report |
| `bot.py` | Chat with the practice bot yourself |
| `policy.txt` | Practice shop's policy |

## Responsible use

- Test only bots you own or have permission to test.
- Remove customer names, emails and order numbers before checking conversations.
- Policy text and replies are sent to a third-party AI service.

## Roadmap

- [ ] Test live website chat widgets, with the owner's permission
- [ ] A larger set of unseen test cases
- [ ] Read policies in tables and headings
- [ ] Web app

## Author

Built by Ali Hamza, learning AI engineering by shipping it.
