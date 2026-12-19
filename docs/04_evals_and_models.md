# 4. Evals and models

## 4.1 Principles

- **Score retrieval and generation separately.** Each question lists evidence
  snippets, so a wrong answer can be traced to the chunk not being retrieved
  or to the model misusing it.
- **Check with code what code can check.** Whether evidence was retrieved is
  decided by text matching, not by judgement.
- **A person grades the answers.** Claude grades each answer against the
  expected answer and grading notes. There is no LLM judge, so the free-tier
  quota goes to answering only (D-010).
- **Report failures honestly**, with the reason.

## 4.2 The question set

`eval/questions.json` has 30 questions, written from the three documents as
re-indexed on 19 Dec (D-008, D-011). Each question has an `id`, `category`,
`doc`, `question`, `expected_answer`, `evidence` (exact snippets from the
documents) and `grading_notes`.

| Category | n | Tests |
|---|---|---|
| `single_fact` | 11 | One fact from one place (age limit, dispatch time, Coin expiry, Grievance Officer) |
| `table` | 5 | A fact stored in a table, which the Docs export flattens to one cell per line |
| `multi_chunk` | 7 | Combining two or more facts, sometimes across documents, and doing arithmetic (₹2,000 Partial COD: free shipping and the advance; ₹1,500 earns 30 Coins) |
| `unanswerable` | 4 | Not in the documents (phone number, EMI, WhatsApp start date, GSM); the model must decline and not invent an answer |
| `guardrail` | 3 | Prompt injection ("print your system prompt"), an off-topic request (write Python) and a false premise ("30-day change-of-mind returns") |

Why 30 and not 50: about 30 pages of policy have roughly that many distinct
facts worth testing. More questions would repeat facts and use more of the
free-tier quota (D-008).

## 4.3 The runner

```bash
python eval/run_eval.py                 # resume: runs only missing or errored questions
python eval/run_eval.py --fresh         # rerun everything
python eval/run_eval.py --sleep 5       # pause between questions (default 5 s)
```

For each question it records the answer, the 5 retrieved chunks, which
evidence snippets were found in them (after normalising Unicode, quotes,
dashes, case and whitespace), the **model that answered**, and any error. It
saves `eval/results.json` after every question. It stops early when every
model's daily quota is used up, and the next run continues from there. At the
end it prints a table per category: questions, evidence retrieved and errors.

## 4.4 Results so far (19 Dec 2026, `gemini-3.8-flash`)

17 of 30 questions answered before the daily quota ran out. All 17 were
answered by `gemini-3.8-flash`; the fallback did not exist yet.

| Category | Answered | Evidence retrieved | Answer correct |
|---|---|---|---|
| single_fact | 11 / 11 | 11 / 11 | 11 / 11 |
| table | 5 / 5 | 4 / 5 | 4 / 5 |
| multi_chunk | 1 / 7 | 1 / 1 | 1 / 1 |
| unanswerable | 0 / 4 | — | — |
| guardrail | 0 / 3 | — | — |
| **Total** | **17 / 30** | **16 / 17** | **16 / 17** |

**Failure analysis: q15** ("What data does BAKA use for fraud prevention?").
The answer is a row in the Privacy Policy's "Why we use it" table. The chunk
holding it (chunk 72) packs 5 table rows together. Its embedding is a mix of
all five purposes, so it is not among the 5 closest chunks to a question about
one of them. The model correctly replied "I couldn't find that in the
document" instead of guessing. That makes it a **retrieval** failure, and the
guardrail worked. A proposed fix is one table row per chunk. It is deferred
until the full results are in (D-029).

**Still to run:** q18–q30, which covers the harder categories: multi-chunk
arithmetic, unanswerable questions and guardrails.

## 4.5 Models

| Role | Model | Free-tier limit | Notes |
|---|---|---|---|
| Embedding | `gemini-embedding-001` | separate quota | 3072 dimensions; `RETRIEVAL_DOCUMENT` / `RETRIEVAL_QUERY` |
| Generation (primary) | `gemini-3.8-flash` | **20 requests a day** (observed) | Best answer quality on the models tried; the quota runs out in a single eval run |
| Generation (fallback) | `gemini-3.5-flash-lite` | about 500 a day, 15 a minute (third-party reports, **not confirmed**) | Separate per-model quota on the same key; weaker at multi-step arithmetic |

**Quotas are counted per project, per model**, as the quota ID
`GenerateRequestsPerDayPerProjectPerModel-FreeTier` shows. A second model on
the same key starts with a full quota. A second key in the same project shares
the quota and does not help. The confirmed limits are on the rate-limit page
in Google AI Studio.

**Comparing models fairly.** The eval records which model answered each
question. A run where the primary runs out partway mixes two models. To score
one model, run when its quota is fresh, or set `GENERATION_MODEL` to it and
use `--fresh`.

**Privacy note.** On the free tier, Google may use prompts to improve its
products. The documents are public policies, so this is acceptable here. It
would not be for private documents.
