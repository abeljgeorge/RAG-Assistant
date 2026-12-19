# 5. Deployment and operations

## 5.1 Environment

- **Local:** Windows 11, Python 3.14 in `venv314/` (git-ignored).
- **Cloud:** Streamlit Community Cloud on Linux. `requirements.txt` pins
  `streamlit`, `chromadb`, `google-genai` and `python-dotenv`, plus
  `pysqlite3-binary` on Linux only.
- **Indexing only:** `google-api-python-client`, `google-auth` and `pypdf`.
  These are not in `requirements.txt`, because the deployed app never touches
  Drive.

## 5.2 API keys and secrets

The app reads `GEMINI_API_KEY` from the environment first (`.env` locally),
then from Streamlit secrets.

**Streamlit Cloud:** app → Settings → Secrets, in TOML:

```toml
GEMINI_API_KEY = "your-gemini-api-key"
```

**Local alternative to `.env`:** `.streamlit/secrets.toml` with the same line.

**`.env` for indexing:**

```
GEMINI_API_KEY=your-gemini-api-key
GOOGLE_SERVICE_ACCOUNT_FILE=path/to/service-account.json
DRIVE_FOLDER_ID=your-drive-folder-id
```

The following are git-ignored and must never be committed: `.env`,
`.streamlit/secrets.toml`, `credentials.json`, `token.json` and the
service-account JSON. Check with `git check-ignore -v <file>`.

## 5.3 Deploy to Streamlit Community Cloud

1. Push the branch, including `chroma_db/`.
2. In Streamlit Cloud, create an app from the repository. Choose the branch
   (currently `streamlit-deploy`) and the main file `app.py`.
3. Add `GEMINI_API_KEY` under Secrets (above).
4. Deploy.

The `pysqlite3` override at the top of `app.py` replaces the server's old
SQLite with the newer one ChromaDB needs. On Windows the package isn't
installed, and the override is skipped.

## 5.4 Run locally

```bash
venv314\Scripts\activate
pip install -r requirements.txt
streamlit run app.py              # opens http://localhost:8501
python rag_system.py              # terminal Q&A instead of the web app
```

## 5.5 Re-index after the documents change

`build_index()` reuses any existing index and does not notice Drive changes.

```bash
pip install google-api-python-client google-auth pypdf
rm -rf chroma_db                  # Windows: rmdir /s /q chroma_db
python rag_system.py              # rebuilds from Drive, then starts terminal Q&A
git add chroma_db && git commit -m "Re-index documents" && git push
```

Afterwards, check that the evidence snippets in `eval/questions.json` still
appear in the new chunks, and rerun the eval with `--fresh`.

## 5.6 Quotas

| Symptom | Meaning | What happens |
|---|---|---|
| Console: `gemini-3.8-flash daily quota used up; falling back to gemini-3.5-flash-lite.` | The primary's 20 requests a day are used up | Answers come from the fallback; the primary is tried again after 1 hour |
| App: "The assistant has reached its daily question limit." | Both models' daily quotas are used up | Wait for the reset (daily quotas reset at midnight Pacific time, 13:30 IST) |
| Eval: "Daily quota exhausted: stopping with N question(s) not run." | Same | Rerun `python eval/run_eval.py` after the reset; it resumes |
| `[429] ... retrying in Ns` | Per-minute limit | Retried automatically with backoff |

## 5.7 Troubleshooting

| Problem | Cause | Fix |
|---|---|---|
| App: "GEMINI_API_KEY is not set" | No key in `.env`, the environment or Secrets | Add it (5.2) |
| App: "Couldn't open the document index" | `chroma_db/` missing or not deployed | Build it locally (5.5) and commit it |
| Answers cover old content | The index predates a document change | Re-index (5.5) |
| `UnicodeEncodeError: 'charmap'` in a Windows terminal | The console can't print ₹ | Set `PYTHONIOENCODING=utf-8` (the eval runner already switches to UTF-8) |
| `chroma_db/` shows as modified after use | ChromaDB writes to its files when queried | Don't commit unless the index was rebuilt |
| Push says "This repository moved" | The GitHub repo was renamed to `abeljgeorge/RAG-Assistant` | `git remote set-url origin https://github.com/abeljgeorge/RAG-Assistant.git` |
