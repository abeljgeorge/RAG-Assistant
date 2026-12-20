# 6. Open items

What is not done yet, known weaknesses and next steps, most important first.

| # | Item | Why it matters | Next step |
|---|---|---|---|
| O-1 | **Rerun q15 and q30 on `gemini-3.8-flash`** | q15's evidence is now retrieved but its answer predates the fix; q30 was answered by the fallback model | After the next quota reset, rerun those two questions and update the grades in [04](04_evals_and_models.md) |
| O-2 | **Choose the model to score** | The 17 results so far measure `gemini-3.8-flash`. With the fallback, a run can mix models | Either finish on 3.8-flash when its quota is fresh, or score `gemini-3.5-flash-lite` with `--fresh` (about 30 of its daily requests) |
| O-3 | **Two retrieval misses left: q21, q30** | q21's Wallet-expiry chunk ranks 6th; q30's false premise pulls the query away from the correct chunk (rank 19) | Try `TOP_K = 6`, or query rewriting / hybrid keyword search; check for regressions with the evidence check |
| O-4 | **Confirm free-tier limits** | Flash-lite's about 500 requests a day comes from third-party sources | Check the rate-limit page in AI Studio and update [04](04_evals_and_models.md) |
| O-5 | **Re-indexing is manual** | `build_index()` doesn't notice changed Drive files, which caused the stale index on 19 Dec | Store each file's `modifiedTime` and rebuild when it changes, or add a `--rebuild` flag |
| O-6 | **Indexing packages aren't listed** | `requirements.txt` holds only app packages by design | Add `requirements-index.txt` |
| O-7 | **Point the git remote at the new repo** | GitHub redirects pushes from the old name | `git remote set-url origin https://github.com/abeljgeorge/RAG-Assistant.git` |
| O-8 | **Merge `streamlit-deploy` into `main` and deploy** | The app isn't live yet | Open a PR, merge, create the Streamlit Cloud app (see [05](05_deployment_and_operations.md)) |
| O-9 | **No automated tests** | Checks so far were by hand (`py_compile`, `AppTest`, live questions) | Add a small `AppTest` smoke test and a chunker unit test |
| O-10 | **Workflow screenshot** | VoC's README shows its pipeline page; this README has only the diagram | Add `docs/images/workflow_panel.png` once the app is deployed |
