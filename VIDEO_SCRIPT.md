# Video outline

Target length 4 minutes 30 seconds. Use your own words while recording.

## 0:00–0:35 — Introduce the problem

“This assistant answers employee questions using the handbook. It returns the section so the employee can verify the answer. When the handbook does not cover a question, it says ‘Please ask HR.’”

Show the repository and the main Python interface.

## 0:35–1:25 — Explain the flow

“I split the Markdown at numbered headings. Each section keeps its title and text. The assistant ranks sections using BM25, checks word coverage, and extracts text or a table row from the best section. It skips the superseded appendix.”

Show `assistant/qa.py`, `assistant/retrieval.py`, and `assistant/extract.py`.

## 1:25–2:35 — Demonstrate answers

Run these commands and compare the results with the handbook.

```powershell
python -m assistant "How many days can I work from home?"
python -m assistant "What is the hotel limit per night for grade G2 in India?"
python -m assistant "Does the company pay for a gym membership?"
```

“The first two answers include the source section. The last question has no supporting policy, so the assistant refuses.”

## 2:35–3:35 — Explain the research

“I compared BM25, MiniLM sentence embeddings, and a weighted hybrid on 35 handwritten questions. The hybrid tied BM25 on this development set. BM25 was faster, so I chose it for the default. These questions also informed development, so I would test a separate set next.”

Show the measured table in `RESEARCH.md`.

## 3:35–4:30 — Verify and close

Run `python -m pytest -q`. Show the tests for a fact, section, date, and refusal.

“I used Codex to help implement and test the project. The assistant extracts handbook text, so it does not need a chat model. I would improve paraphrase matching and multi-part questions with more evaluation time.”

Keep the invitation email, generated files, and any credentials out of the recording.
