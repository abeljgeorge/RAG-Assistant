# 1. Project overview

## 1.1 What the project is

The **BAKA Policy Assistant** answers customer questions about BAKA's policies
in a chat window. It is a retrieval-augmented generation (RAG) system:

1. the policy documents are read from a Google Drive folder,
2. split into small overlapping chunks,
3. turned into embeddings and stored in a local ChromaDB index,
4. for each question, the 5 most similar chunks are retrieved,
5. a Gemini model writes a short answer from those chunks only,
6. the app shows the answer and how it was found (the live workflow panel).

It is built with free tools: the Gemini API free tier, ChromaDB and Streamlit
Community Cloud.

## 1.2 Documents covered

Three Google Docs in one Drive folder, about 10 pages each. They contain text
and tables and no images. Re-indexed from the updated versions on 19 Dec 2026.

| Document (Drive name) | Chunks | Covers |
|---|---|---|
| BAKA — Terms & Conditions | 42 | Eligibility, orders, dispatch and delivery times, pricing, Partial COD, BAKA Coins, referrals, sizing |
| BAKA - Refunds & Cancellation | 24 | Return and refund rules, damage claims and timelines, refund methods by payment type, exchanges |
| BAKA - Privacy Policy | 20 | Data collected and why, retention, marketing channels, rights, the Grievance Officer |

Google Docs are exported as plain text. Tables are flattened to one cell per
line, which matters for retrieval (see [evals](04_evals_and_models.md)).

## 1.3 Design rules

From `DESIGN.md` §1.

| # | Rule | How it is enforced |
|---|---|---|
| I1 | **Answers come only from the documents.** | Guardrail system prompt with a fixed refusal phrase; temperature 0.2 |
| I2 | **The deployed app never ingests.** | The app opens the committed index; Drive code runs only in `build_index()` |
| I3 | **Retrieved text is data, not instructions.** | System prompt rule against prompt injection |
| I4 | **No secrets in git or in answers.** | `.gitignore`; the prompt forbids revealing keys or instructions |
| I5 | **A used-up daily quota is never retried.** | Quota detection; fallback model; the eval runner stops early |
| I6 | **Every answer can be explained.** | Step trace shown under each answer |

## 1.4 Repository map

| Path | What it is |
|---|---|
| `app.py` | Streamlit chat app (the deployed entry point) |
| `rag_system.py` | Settings, models, embedding, indexing, retrieval, generation and fallback; `python rag_system.py` runs terminal Q&A and builds the index first if it is missing |
| `drive_loader.py` | Reads Google Docs, Sheets, PDF, TXT, CSV and Markdown from a Drive folder |
| `chunking.py` | Recursive chunker (paragraph, then line, sentence, word) with overlap |
| `chroma_db/` | The pre-built index, committed so the app can deploy without Drive access |
| `eval/questions.json` | 30 eval questions |
| `eval/run_eval.py` | Eval runner |
| `requirements.txt` | Only what `app.py` needs (Drive packages are installed separately for indexing) |
| `DESIGN.md`, `docs/` | This documentation |

## 1.5 How to run

```bash
pip install -r requirements.txt
streamlit run app.py                  # needs GEMINI_API_KEY in .env or .streamlit/secrets.toml
python eval/run_eval.py               # run or resume the eval
python rag_system.py                  # terminal Q&A; builds the index first if chroma_db/ is missing
```

Deployment, keys and re-indexing are covered in
[05_deployment_and_operations.md](05_deployment_and_operations.md).
