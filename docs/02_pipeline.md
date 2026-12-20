# 2. Pipeline

Two flows. **Indexing** runs once, locally, whenever the documents change.
**Answering** runs for every question, locally or on Streamlit Cloud. The
workflow panel in the app shows steps 5–7 live for each question.

| # | Step | Flow | Code | Model |
|---|---|---|---|---|
| 1 | Load | Indexing | `drive_loader.fetch_drive_folder_texts` | none |
| 2 | Chunk | Indexing | `chunking.chunk_text` | none |
| 3 | Embed documents | Indexing | `rag_system.embed_texts` (`RETRIEVAL_DOCUMENT`) | `gemini-embedding-001` |
| 4 | Store | Indexing | `rag_system.build_index` → ChromaDB | none |
| 5 | Embed question | Answering | `embed_texts` (`RETRIEVAL_QUERY`) | `gemini-embedding-001` |
| 6 | Retrieve | Answering | `collection.query`, top 5 | none |
| 7 | Generate (+ fallback) | Answering | `rag_system._generate` | `gemini-3.8-flash`, then `gemini-3.5-flash-lite` |

---

## Step 1 — Load

- **What:** lists every file directly inside the Drive folder and extracts its
  text.
- **How:** Drive API v3, read-only scope, with a service account. The folder is
  shared with the service account's email as Viewer. Google Docs are exported
  as `text/plain` and Sheets as `text/csv`. PDFs are read with `pypdf`, and
  TXT, CSV and Markdown are downloaded directly. Other types are skipped with a
  message.
- **Why a service account:** no browser login, so indexing can run unattended.
- **Note:** a Docs export flattens tables to one cell per line,
  tab-separated. So each Google Doc is also exported as **Markdown**, which
  keeps a table row on one line; it is used only to build table chunks
  (step 2).

## Step 2 — Chunk

- **What:** splits each document into chunks of at most **400 characters**.
  Each chunk starts with the last **80 characters** of the previous chunk.
- **How:** recursive splitting. It tries paragraph breaks, then line breaks,
  then sentences, then words, so a chunk is rarely cut mid-sentence.
- **Why these sizes:** policy documents are dense with short facts (times,
  amounts, conditions). Small chunks keep each fact close to its own
  embedding. The overlap keeps a sentence that crosses a boundary findable.
  The result is 86 text chunks for about 30 pages.
- **Table chunks:** in the plain-text export a table becomes one cell per
  line, so a chunk mixes fragments of several rows and a question about one
  row can miss it (q15 in the eval). `chunking.table_chunks()` adds **one
  extra chunk per table**: the document title and section heading, then the
  rows one per line (`cell | cell`). The text chunks are unchanged. 3 tables
  give 3 chunks, so the index holds **89**.

## Steps 3–4 — Embed and store

- Chunks are embedded in batches of 20 with `gemini-embedding-001` (3072
  dimensions) and task type `RETRIEVAL_DOCUMENT`.
- Each chunk is stored in the ChromaDB collection `drive_docs` with
  `metadata.source` set to the file name.
- `chroma_db/` is committed to git. The deployed app uses it as is.
- If the collection already has chunks, `build_index()` stops there. It does
  not check Drive for changes.

## Step 5 — Embed the question

The question is embedded with the same model and task type `RETRIEVAL_QUERY`.
This is one embedding request per question. It has its own free-tier quota,
separate from generation.

## Step 6 — Retrieve

ChromaDB returns the **5 closest chunks** (`TOP_K = 5`) with their distances.
Lower distance means a closer match. 5 chunks of about 400 characters give the
model enough context for questions that need two or three facts, and keep the
prompt short.

## Step 7 — Generate, with fallback

- The 5 chunks are sent with the question, each tagged with its source. The
  guardrail system prompt is in `DESIGN.md` §6. Temperature is 0.2.
- **Primary model:** `gemini-3.8-flash`. Its free tier allows 20 requests a
  day.
- **Fallback:** if the primary returns a **per-day** 429, the same question is
  sent to `gemini-3.5-flash-lite`, which has its own quota. The primary is then
  skipped for an hour (`PRIMARY_COOLDOWN_SECONDS`) and tried again after that,
  so the app returns to it once the quota resets.
- Other transient errors (per-minute 429, 500, 503 and 504) are retried with
  backoff. Per-day 429s are never retried.

## The live workflow panel

`answer_query(collection, query, trace=[])` appends one entry per step:
`embed`, `retrieve` and `generate`, each with its timing and results. The app
stores the trace with each message and shows it in a **"How this answer was
found (N s)"** expander under the answer:

1. **Embed the question:** model, vector size, time.
2. **Search the index:** "the 5 closest of 89 chunks", then each chunk with
   its source document, distance and full text.
3. **Write the answer from those chunks:** the model that answered, with a
   note when it was the fallback, and the time.

The panel is how to check an answer. If a chunk with the answer is not in the
list, the problem is retrieval. If the chunk is there but the answer is wrong,
the problem is generation.
