# BAKA Policy Assistant (Drive RAG)

A retrieval-augmented chat assistant that answers customer questions from
BAKA's policy documents (**Terms & Conditions, Refunds & Cancellation, Privacy
Policy**). The documents live in a Google Drive folder. They are indexed once,
and the index ships with the app, so the deployed app never touches Drive.
Answers come only from the documents. When the documents don't cover a
question, the assistant says "I couldn't find that in the document" instead of
guessing.

## What it produces

A Streamlit chat app, deployable on Streamlit Community Cloud. Every answer
has a **"How this answer was found"** panel: a live view of the workflow for
that question. It shows the embedding step, the 5 chunks retrieved (with
source document and distance), which model wrote the answer (and whether it
was the fallback), and how long each step took.

## How it works

Two flows share one ChromaDB index. Model calls are blue, plain code is white
and data is grey.

```mermaid
flowchart TB
  subgraph INDEX["Indexing: run once, offline (python rag_system.py when chroma_db/ is missing)"]
    DRIVE["Google Drive folder<br/>3 Google Docs"] --> LOAD["Load<br/>service account, export as text"]
    LOAD --> CHUNK["Chunk<br/>recursive, 400 chars, 80 overlap"]
    CHUNK --> EMBD["Embed<br/>gemini-embedding-001"]
    EMBD --> DB[("chroma_db/<br/>86 chunks, tracked in git")]
  end
  subgraph ASK["Answering: every question (app.py)"]
    Q["Question"] --> EMBQ["1 Embed question<br/>gemini-embedding-001"]
    EMBQ --> RET["2 Retrieve<br/>top 5 by distance"]
    DB --> RET
    RET --> GEN["3 Generate<br/>gemini-3.8-flash, guardrail prompt"]
    GEN -.->|daily quota used up| FB["3b Fallback<br/>gemini-3.5-flash-lite"]
    GEN --> ANS["Answer + workflow panel"]
    FB --> ANS
  end
  classDef model fill:#eef5fe,stroke:#257de0,color:#191919
  classDef code fill:#ffffff,stroke:#9a9a9a,color:#191919
  classDef data fill:#f5f5f3,stroke:#9a9a9a,color:#191919
  class EMBD,EMBQ,GEN,FB model
  class LOAD,CHUNK,RET code
  class DRIVE,DB,Q,ANS data
```

Each daily quota on the Gemini free tier counts one model only. When
`gemini-3.8-flash` runs out (20 requests a day), answers come from
`gemini-3.5-flash-lite` until the quota resets, and the panel says so.

## Run it

```bash
pip install -r requirements.txt
# .env:  GEMINI_API_KEY=...
streamlit run app.py
```

Rebuilding the index (only after the Drive documents change) needs the Drive
packages and a service account:

```bash
pip install google-api-python-client google-auth pypdf
# .env also needs DRIVE_FOLDER_ID and GOOGLE_SERVICE_ACCOUNT_FILE
rm -rf chroma_db && python rag_system.py
```

Evaluation, 30 questions graded by hand:

```bash
python eval/run_eval.py            # resumes; --fresh to start over
```

Documentation: [docs/README.md](docs/README.md). Engineering design:
[DESIGN.md](DESIGN.md). Deployment and API keys:
[docs/05_deployment_and_operations.md](docs/05_deployment_and_operations.md).

## License

[MIT](LICENSE)
