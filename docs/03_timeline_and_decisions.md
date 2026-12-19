# 3. Timeline and decisions

A chronological record of what was done, when, why, and what changed from the
plan. Times are IST (UTC+5:30). Sources are the git history and the session
transcripts. Decision IDs refer to the [decision log](07_decision_log.md).

---

## 3.1 Phase 1 — First build (6 Oct 2026)

| When | What | Why / notes |
|---|---|---|
| 6 Oct, 12:38 | Commit `75147d6`: **Drive RAG assistant**. It has the Drive loader (service account; Docs, Sheets, PDF, TXT, CSV, MD), the recursive chunker (400/80), `gemini-embedding-001` with ChromaDB, top-5 retrieval, generation with `gemini-3.8-flash` at temperature 0.2, the guardrail system prompt, retry with backoff, and a terminal Q&A loop. | D-001…D-007. The index is built on the first run and reused after that. |

## 3.2 Phase 2 — Eval design and re-index (19 Dec 2026)

| When | What | Why / notes |
|---|---|---|
| 19 Dec, 20:15 | User asked whether a 50-question eval is too many. | — |
| 20:36 | The corpus is 3 Docs of about 10 pages each, text and tables only. The eval is a one-off check on the free tier. **Settled on 30 questions** (D-008), with **no images** (D-009). | 50 questions on about 30 pages would repeat facts; 30 covers every category with fewer requests. |
| 20:41 | **Claude grades the answers by hand** (D-010); there is no LLM judge through the API. Two files to be created: `eval/questions.json` and `eval/run_eval.py`. | The user has Claude tokens to spare; a free-tier judge would use up the same generation quota. |
| 20:47 | The user attached the **3 updated documents** as PDFs and asked to re-index and run, using `venv314`, and to delete unwanted files (D-012, D-013). | The documents had changed. |
| ~20:50 | **Problem:** the old index held only one document, the earlier "BAKA — POLICY PACK", because `build_index()` never checks Drive again. **Fix:** deleted `chroma_db/` and re-indexed: **86 chunks** (T&C 42, Refunds 24, Privacy 20). Deleted the broken `venv` (it pointed to a missing Python 3.10), `__pycache__`, `test1.py` and `test1.ipynb`. | — |
| ~20:55 | Wrote **30 questions** from the new documents (D-011): 11 single fact, 5 table, 7 multi-chunk, 4 unanswerable, 3 guardrail. All evidence snippets were checked against the new index. | Each question has evidence snippets, so retrieval is scored separately from generation. |
| ~21:00 | **First eval run.** 17 questions answered (16 pass). At q18 the free tier's **20 generate requests a day** on `gemini-3.8-flash` ran out (429 `GenerateRequestsPerDayPerProjectPerModel-FreeTier`). Each failing question also spent about 30 s in backoff retries. | Results in [evals](04_evals_and_models.md). |

## 3.3 Phase 3 — Streamlit deployment (19 Dec 2026)

| When | What | Why / notes |
|---|---|---|
| ~21:00 | User request: prepare the project for **Streamlit Community Cloud** (D-014). The steps were a chat UI, the pysqlite3 override, a cached pre-built index with no Drive ingestion, the key from `os.getenv` or `st.secrets`, a clean `requirements.txt`, a `.gitignore` for secrets, and a syntax check. | — |
| ~21:05 | **Built:** `app.py` (D-015…D-017) and lazy Drive imports and Gemini client in `rag_system.py` (D-018). Also a `requirements.txt` with only the app's packages, with `pysqlite3-binary` for Linux only (D-019), and a rewritten `.gitignore` that tracks `chroma_db/` (D-015). | Before this, importing `rag_system` failed without Drive env vars and Drive packages, which would have broken the cloud app. |
| ~21:10 | **Checks passed:** `py_compile` for all files; a Streamlit `AppTest` smoke test (no exceptions, title present, chat input present); `git check-ignore` (secrets ignored, `chroma_db/` tracked). | — |
| 21:16 | Commits `15f9b6c` (LICENSE holder) and `0054c5c` (app, eval set, tracked index), pushed to branch **`streamlit-deploy`** (D-020). | — |
| 21:22 | Explained how to give API keys in TOML: `GEMINI_API_KEY = "..."` in the app's Secrets on Streamlit Cloud, or in `.streamlit/secrets.toml` locally. | See [deployment](05_deployment_and_operations.md). |

## 3.4 Phase 4 — Quotas and fallback model (19–20 Dec 2026)

| When | What | Why / notes |
|---|---|---|
| 21:30 | User: make the runner **stop at the first daily-quota error**, and find a free model with a higher quota. | — |
| ~21:45 | **Built:** `is_daily_quota_error()`. Per-day 429s are no longer retried (D-021). The eval runner saves and stops with "Daily quota exhausted: stopping with N question(s) not run" (D-022). The app shows a daily-limit message. Tested live: the runner stopped after one question in about 15 s. | **Bug found and fixed:** the first version used `e` after its `except` block, where Python has already deleted it; a flag fixed it. |
| ~22:00 | Listed the models the key can use. Third-party sources report free-tier Flash-Lite at about 500 requests a day and 15 a minute. This is **not confirmed**; AI Studio's rate-limit page has the real figures. | — |
| 22:45 | User asked whether switching models needs another API key. **No:** the quota ID shows the limit is counted **per project, per model**, so the same key gets a fresh quota on another model. | — |
| 22:46 | User: keep **`gemini-3.5-flash-lite` as a fallback** (D-023). **Built** `_generate()`: the primary first; on a per-day 429, the fallback answers; the primary is skipped for 1 hour (D-024). `answer_query` now also returns the model used, and the eval records it per question (D-025). Tested live with 2 questions: both answered by the fallback in 1.2–1.7 s. | Flash-lite gave the rule ("2 Coins per ₹100") but not the computed 30 Coins: weaker on multi-step questions. |
| 20 Dec, 00:54 | Commit `cbf9814`, pushed. The `chroma_db/` changes (written by ChromaDB during queries) and the partial `eval/results.json` were left out on purpose (D-026). | GitHub reported that the repository moved to `abeljgeorge/RAG-Assistant`; the push went through via redirect. |

## 3.5 Phase 5 — Documentation and live workflow (20 Dec 2026)

| When | What | Why / notes |
|---|---|---|
| 00:57 | User: update the README and documentation **like the VoC project** (live workflow and the rest) (D-027). | — |
| ~01:00 | **Built the live workflow panel** (D-028): `answer_query(trace=...)` records the embed, retrieve and generate steps with timings, chunk sources, distances and the model used. The app shows them in "How this answer was found" under each answer. Tested with `AppTest` and one real question. | The VoC project replays its pipeline on a page. For a RAG, the useful live view is each question's own path through the pipeline. |
| ~01:05 | **Regression found and fixed:** commit `cbf9814` had deleted the terminal Q&A loop (`main()`) at the end of `rag_system.py`. Restored; it now prints which model answered. | It happened because the fallback edit replaced everything from the generation call to the end of the file. |
| ~01:10 | Wrote `README.md` (Mermaid flow diagram), `DESIGN.md` and `docs/01`–`07`. | — |
