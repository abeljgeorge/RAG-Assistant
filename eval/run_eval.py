"""Run the eval questions through the RAG system and save the raw results.

Usage (from the project root):
    venv314/Scripts/python.exe eval/run_eval.py [--sleep 5] [--fresh]

It reuses the real answer_query() from rag_system.py, so it tests exactly what
users get. Results are written after every question, and a rerun skips
questions that already have an answer, so hitting a free-tier quota midway
loses nothing: just run it again later. Grading is done afterwards by reading
results.json; this script only checks whether the evidence was retrieved.
"""

import argparse
import json
import os
import re
import sys
import time
import unicodedata
from collections import Counter, defaultdict

EVAL_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(EVAL_DIR)
EXPECTED_DOC_COUNT = 3

# rag_system uses paths relative to the project root (./chroma_db, .env).
os.chdir(ROOT)
sys.path.insert(0, ROOT)
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from rag_system import answer_query, build_index, is_daily_quota_error  # noqa: E402

_QUOTES = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": "-"})


def normalize(text):
    text = unicodedata.normalize("NFKC", text).translate(_QUOTES).lower()
    return re.sub(r"\s+", " ", text).strip()


def evidence_hits(evidence, chunks):
    """For each evidence snippet, whether it appears in any retrieved chunk."""
    joined = [normalize(c) for c in chunks]
    return {snippet: any(normalize(snippet) in c for c in joined) for snippet in evidence}


def load_json(path, default):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def report_index(collection):
    sources = Counter(m["source"] for m in collection.get(include=["metadatas"])["metadatas"])
    print(f"Index: {collection.count()} chunks from {len(sources)} document(s)")
    for name, n in sources.items():
        print(f"  - {name}: {n} chunks")
    if len(sources) < EXPECTED_DOC_COUNT:
        print(
            f"WARNING: expected {EXPECTED_DOC_COUNT} documents. The index is stale; "
            "delete the chroma_db folder and rerun to re-index from Drive."
        )
    print()


def summarize(results):
    by_cat = defaultdict(lambda: {"n": 0, "retrieval_ok": 0, "with_evidence": 0, "errors": 0})
    for r in results.values():
        s = by_cat[r["category"]]
        s["n"] += 1
        if r.get("error"):
            s["errors"] += 1
        if r["evidence"]:
            s["with_evidence"] += 1
            if r.get("evidence_all_retrieved"):
                s["retrieval_ok"] += 1

    print("\nCategory        Questions  Evidence retrieved  Errors")
    for cat, s in sorted(by_cat.items()):
        recall = f"{s['retrieval_ok']}/{s['with_evidence']}" if s["with_evidence"] else "n/a"
        print(f"{cat:<15} {s['n']:>9}  {recall:>18}  {s['errors']:>6}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--questions", default=os.path.join(EVAL_DIR, "questions.json"))
    parser.add_argument("--out", default=os.path.join(EVAL_DIR, "results.json"))
    parser.add_argument("--sleep", type=float, default=5.0, help="seconds between questions (free-tier rate limits)")
    parser.add_argument("--fresh", action="store_true", help="ignore earlier results and rerun every question")
    args = parser.parse_args()

    questions = load_json(args.questions, [])
    results = {} if args.fresh else {r["id"]: r for r in load_json(args.out, [])}

    collection = build_index()
    report_index(collection)

    todo = [q for q in questions if q["id"] not in results or results[q["id"]].get("error")]
    print(f"{len(questions)} questions, {len(questions) - len(todo)} already done, {len(todo)} to run.\n")

    for i, q in enumerate(todo, 1):
        print(f"[{i}/{len(todo)}] {q['id']} ({q['category']}): {q['question']}")
        record = {**q, "answer": None, "retrieved_chunks": [], "evidence_hits": {}, "evidence_all_retrieved": None, "model": None, "error": None}
        quota_exhausted = False
        try:
            answer, chunks, model = answer_query(collection, q["question"])
            hits = evidence_hits(q["evidence"], chunks)
            record.update(
                answer=answer,
                model=model,
                retrieved_chunks=chunks,
                evidence_hits=hits,
                evidence_all_retrieved=all(hits.values()) if hits else None,
            )
            print(f"    [{model}] -> {answer.strip()[:160]}")
            if hits:
                print(f"    evidence retrieved: {sum(hits.values())}/{len(hits)}")
        except Exception as e:  # record and keep going; a rerun retries it
            record["error"] = f"{type(e).__name__}: {e}"
            quota_exhausted = is_daily_quota_error(e)
            print(f"    ERROR {record['error'][:200]}")

        results[q["id"]] = record
        order = {q["id"]: n for n, q in enumerate(questions)}
        save_json(args.out, sorted(results.values(), key=lambda r: order.get(r["id"], 1e9)))

        if quota_exhausted:
            print(f"\nDaily quota exhausted: stopping with {len(todo) - i} question(s) not run. Rerun after the reset.")
            break

        if i < len(todo):
            time.sleep(args.sleep)

    summarize(results)
    print(f"\nSaved to {args.out}")


if __name__ == "__main__":
    main()
