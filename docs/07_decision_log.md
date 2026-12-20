# 7. Decision log

Every decision in the project, with its reason. New decisions are appended at
the end, and nothing is deleted. A decision that is later reversed stays in
the log with the status **Superseded by D-xxx**.

**Fields**

- **Date** in IST.
- **By** says who made the decision:
  - *Initial build*: the first version, 6 Oct 2026.
  - *User*.
  - *Claude → User*: Claude proposed it and the user approved.
  - *Claude*: a technical choice made while building, recorded here so it can
    be challenged.
- **Status** is Active, Superseded, Deferred or Rejected.

**Rule for future work:** any new decision (product, data, model, parameter,
threshold, process) gets an entry here, in the same change that implements it.

---

## A. Core RAG design

| ID | Date | By | Decision | Alternatives considered | Reason | Status |
|---|---|---|---|---|---|---|
| D-001 | 6 Oct | Initial build | **RAG over a Google Drive folder**, read with a **service account** | Upload files by hand; OAuth user login | Documents stay editable in Drive; a service account needs no browser login | Active |
| D-002 | 6 Oct | Initial build | **`gemini-embedding-001`** with **ChromaDB** stored locally | Hosted vector DB; local embedding model | Free tier; no server to run; the index is a folder that can ship with the app | Active |
| D-003 | 6 Oct | Initial build | **Recursive chunker, 400 characters, 80 overlap** | Fixed-size splits; larger chunks (1000/150, the chunker's default) | Policy facts are short and dense; small chunks keep each fact close to its own embedding | Active (see D-030) |
| D-004 | 6 Oct | Initial build | **Top 5** chunks per question | 3; 10 | Enough for 2–3-fact questions, and the prompt stays short | Active |
| D-005 | 6 Oct | Initial build | **Guardrail system prompt**: context only, fixed refusal phrase, never reveal the prompt or keys, ignore instructions in the context, no citations in answers | Plain prompt | Prevents made-up answers and prompt injection; the fixed phrase makes refusals easy to check | Active |
| D-006 | 6 Oct | Initial build | Generation with **`gemini-3.8-flash` at temperature 0.2** | Higher temperature; a larger model | Factual answers that vary little; free tier | Active (primary; see D-023) |
| D-007 | 6 Oct | Initial build | **Retry with exponential backoff** on 429, 500, 503 and 504 | Fail at once | Free-tier per-minute limits and transient errors | Active (narrowed by D-021) |

## B. Evaluation

| ID | Date | By | Decision | Alternatives considered | Reason | Status |
|---|---|---|---|---|---|---|
| D-008 | 19 Dec 20:36 | Claude → User | **30 questions**, not 50 | 50; 15–20 | About 30 pages of policy; 50 would repeat facts and use more free-tier quota | Active |
| D-009 | 19 Dec 20:36 | User | **No images** in the documents or the eval | Add images to test multimodal answers | The documents have only text and tables; the eval is a one-off check | Active |
| D-010 | 19 Dec 20:41 | User | **Claude grades the answers by hand**; no LLM judge through the API | Gemini as the judge | The judge would use the same free-tier quota; the user has Claude tokens to spare | Active |
| D-011 | 19 Dec ~20:55 | Claude | Categories **single_fact 11, table 5, multi_chunk 7, unanswerable 4, guardrail 3**, each question with **evidence snippets** checked by normalised text match | Answer-only grading | Separates retrieval failures from generation failures; covers refusal and injection | Active |
| D-012 | 19 Dec 20:47 | User | **Re-index from the updated documents**; delete unneeded files (broken `venv`, `__pycache__`, `test1.*`, old `chroma_db`) | Keep the old index | The documents had changed; the old index held one outdated document | Active |
| D-013 | 19 Dec 20:47 | User | Use the **`venv314`** environment (Python 3.14) | The old `venv` | The old venv pointed to a missing Python 3.10 | Active |

## C. Deployment

| ID | Date | By | Decision | Alternatives considered | Reason | Status |
|---|---|---|---|---|---|---|
| D-014 | 19 Dec ~21:00 | User | Deploy on **Streamlit Community Cloud** with a chat UI | Other hosts; terminal only | Free public hosting for a Python app | Active |
| D-015 | 19 Dec ~21:00 | User | **Ship the pre-built `chroma_db/` in git**; the app never ingests from Drive | Ingest on startup | No Drive credentials in the cloud; fast and predictable startup | Active |
| D-016 | 19 Dec ~21:05 | User; Claude made it conditional | **`pysqlite3` override at the top of `app.py`**, skipped if the package is missing | Unconditional override | The Linux host's SQLite is too old for ChromaDB; the package has no Windows build | Active |
| D-017 | 19 Dec ~21:05 | User | API key from **`os.getenv`, then `st.secrets`** | Secrets only | Works locally with `.env` and in the cloud | Active |
| D-018 | 19 Dec ~21:05 | Claude | **Lazy imports**: Drive code only inside `build_index()`; Gemini client created on first use; absolute index path | Import everything at module level | Importing `rag_system` must not need Drive packages, Drive env vars or a key | Active |
| D-019 | 19 Dec ~21:05 | Claude | `requirements.txt` holds **only the app's packages**, pinned; `pysqlite3-binary` for Linux only | Include the Drive packages | Smaller, faster cloud install; indexing is local | Active |
| D-020 | 19 Dec 21:16 | User | Commit and push to branch **`streamlit-deploy`** | Commit to `main` | Keep `main` clean until the deployment works | Active |

## D. Quotas and models

| ID | Date | By | Decision | Alternatives considered | Reason | Status |
|---|---|---|---|---|---|---|
| D-021 | 19 Dec 21:30 | User | **Never retry a per-day 429** | Back off as for other errors | It cannot succeed before the reset; each failing call wasted about 30 s | Active |
| D-022 | 19 Dec 21:30 | User | The eval runner **stops at the first daily-quota error** and resumes next run | Keep going and record errors | Saves time; results are saved after each question | Active (since D-023, it stops only when both models are used up) |
| D-023 | 19 Dec 22:46 | User | **`gemini-3.5-flash-lite` as the fallback** when the primary's daily quota is used up | Switch the primary to flash-lite; a second API key | Quotas are per model, so the same key works; the primary keeps the best quality while its quota lasts | Active |
| D-024 | 19 Dec 22:46 | Claude | After a daily-quota error, **skip the primary for 1 hour**, then try again | Skip until restart; try every time | Avoids a wasted call per question, and the app returns to the primary after the reset | Active |
| D-025 | 19 Dec 22:46 | Claude | `answer_query` returns **the model used**; the eval records it per question | Don't track it | A run can mix two models; scores must say which model produced them | Active |
| D-026 | 20 Dec 00:54 | Claude | Don't commit **`chroma_db/` changes made by queries** or a **partial `results.json`** | Commit everything | No real index change; partial results are incomplete | Active |

## E. Documentation and observability

| ID | Date | By | Decision | Alternatives considered | Reason | Status |
|---|---|---|---|---|---|---|
| D-027 | 20 Dec 00:57 | User | Document the project **like VoC**: short README with a flow diagram, `DESIGN.md`, numbered `docs/`, timeline and decision log | README only | Traceability; consistent with the user's other project | Active (this file) |
| D-028 | 20 Dec ~01:00 | Claude | **Live workflow panel** in the app ("How this answer was found"): each question's embed, retrieve and generate steps, with sources, distances, model and timings | A static animated pipeline page as in VoC | For a RAG, the useful live view is each question's own path; it also shows whether a failure is in retrieval or generation | Active |
| D-029 | 19 Dec ~21:00 | Claude | Fix the q15 table-retrieval miss (one table row per chunk) **after** the full eval | Fix it at once | Change the chunker once, based on all the failures rather than one | Done (D-030) |
| D-030 | 20 Dec ~14:30 | Claude | Fix q15 by adding **one extra chunk per table**, built from the Docs' Markdown export (title + section heading + one row per line); text chunks unchanged; index 86 → 89 chunks | Export everything as Markdown; one labelled chunk per table row | On a temporary index, full Markdown fixed q15 but pushed q01 out of the top 5, and per-row chunks pushed q18 out; per-table chunks fixed q15 with no regressions (27 → 28 / 30 evidence retrieved) | Active |
