# Research note

## 1. Chunking

| Option | Strength | Limitation |
| --- | --- | --- |
| Section headings | Keeps the citation, policy, and table together | Long sections may contain several facts |
| Fixed word windows with overlap | Predictable size and some boundary context | Can split a table or mix two policies |

I chose headings because the handbook already has numbered sections. Each section retains its exact heading. Appendix A is excluded because it contains superseded policies.

## 2. Retrieval

| Option | Strength | Limitation |
| --- | --- | --- |
| BM25 | Fast lexical ranking for policy names and numbers | Can miss paraphrases |
| MiniLM embeddings | Compares sentence vectors by cosine similarity | Requires a model download and more CPU time |
| Hybrid | Combines normalized BM25 and positive cosine scores | Adds model cost and needs weight tuning |

I chose BM25 for the default. On my development questions hybrid did not improve the score. The experiment uses weights of 0.65 for normalized BM25 and 0.35 for cosine similarity.

Sources
- [Robertson and Zaragoza, The Probabilistic Relevance Framework](https://www.ccs.neu.edu/home/vip/teach/IRcourse/IR_surveys/robertson_foundations.pdf)
- [Reimers and Gurevych, Sentence-BERT](https://aclanthology.org/D19-1410/)

## 3. Stopping unsupported answers

The assistant extracts text and table rows from the selected section. It checks the top five candidates for meaningful word overlap, requires at least 45% query coverage and a relatively rare matching word or matching phrase in the section title and text, and rejects unknown words. When the check fails it returns exactly `Please ask HR` with a null section. This conservative rule can reject valid paraphrases and can miss unsupported conditions. Questions cannot instruct the extractor to use outside knowledge.

## 4. Measured results

The 35 handwritten questions are in `evaluation/cases.py`. They include 29 answerable and 6 out-of-scope questions. Run `python -m evaluation.measure --verbose`. Facts are checked by required text fragments and section IDs are checked separately. Refusals count as correct when the result has no section.

| Method | Right fact and section | Right section | Answer correct | Refusals | False refusals | Mean warm time |
| --- | --- | --- | --- | --- | --- | --- |
| BM25 | 35/35 | 35/35 | 35/35 | 6/6 | 0/29 | 0.71 ms |
| MiniLM | 34/35 | 34/35 | 34/35 | 6/6 | 0/29 | 17.64 ms |
| Hybrid | 35/35 | 35/35 | 35/35 | 6/6 | 0/29 | 13.92 ms |

Measured on Windows CPU with one OpenMP and MKL thread. Times cover retrieval and extraction after index creation. The first MiniLM model load and section encoding took about 19.38 seconds with the model already downloaded. The methods share the same lexical coverage check. MiniLM confused weekly home working with temporary fully remote work.

These questions also informed development, so the results are not a held-out estimate. The fragment checks cannot fully judge whether every detail is correct. I would next test independently written paraphrases and unsupported exceptions. The expected facts are specific to my generated handbook.
