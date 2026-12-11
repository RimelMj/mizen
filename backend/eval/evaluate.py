"""Day 6: measure how well the search finds the right article.

Usage (from the repo root, with Qdrant running and index.py already executed):
    python backend/eval/evaluate.py
    python backend/eval/evaluate.py --same-language     # French questions only search French chunks...
    python backend/eval/evaluate.py --save              # also write backend/eval/last_run.json

Each line of questions.jsonl is a question and the article that answers it:
    {"id": "...", "language": "fr", "question": "...", "expected": [{"law": "loi_2016_71", "article": 6}]}
A question is a "hit at k" when a chunk of an expected article is among the k first results,
in French or in Arabic (the two versions of an article say the same thing).

Metrics:
    hit@k  share of questions whose answer is in the first k results (k = 1, 3, 5)
    MRR    mean of 1/rank of the first correct result (1.0 = always first, 0.5 = always second)
"""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "app"))
import search as S  # noqa: E402

QUESTIONS = HERE / "questions.jsonl"
CUTOFFS = (1, 3, 5)


def rank_of(hits: list[dict], expected: list[dict]) -> int | None:
    """1-based position of the first result that belongs to an expected article."""
    for rank, hit in enumerate(hits, start=1):
        law = hit["doc_id"].rsplit("_", 1)[0]  # "loi_2016_71_fr" -> "loi_2016_71"
        if any(law == e["law"] and hit["article"] == e["article"] for e in expected):
            return rank
    return None


def metrics(ranks: list[int | None]) -> dict:
    n = len(ranks)
    result = {"questions": n}
    for k in CUTOFFS:
        result[f"hit@{k}"] = round(sum(1 for r in ranks if r and r <= k) / n, 3)
    result["mrr"] = round(sum(1 / r for r in ranks if r) / n, 3)
    return result


def evaluate(client, model, questions: list[dict], k: int, same_language: bool, model_name: str) -> list[dict]:
    results = []
    for q in questions:
        language = q["language"] if same_language else None
        hits = S.search(client, model, q["question"], k, language, model_name)
        results.append({**q, "rank": rank_of(hits, q["expected"]),
                        "top": [(h["id"], round(h["score"], 3)) for h in hits[:3]]})
    return results


def report(results: list[dict]) -> dict:
    print(f"\n{'':8}{'questions':>10}{'hit@1':>8}{'hit@3':>8}{'hit@5':>8}{'MRR':>8}")
    summary = {}
    for name, subset in (("all", results), ("french", [r for r in results if r["language"] == "fr"]),
                         ("arabic", [r for r in results if r["language"] == "ar"])):
        m = metrics([r["rank"] for r in subset])
        summary[name] = m
        print(f"{name:8}{m['questions']:>10}{m['hit@1']:>8.2f}{m['hit@3']:>8.2f}{m['hit@5']:>8.2f}{m['mrr']:>8.2f}")
    misses = [r for r in results if not r["rank"] or r["rank"] > 3]
    if misses:
        print("\nQuestions whose answer is not in the top 3:")
        for r in misses:
            expected = ", ".join(f"{e['law']} art {e['article']}" for e in r["expected"])
            print(f"  {r['id']}  (expected {expected}; found at rank {r['rank'] or 'none'})")
            print(f"    {r['question']}")
            for chunk_id, score in r["top"]:
                print(f"      got {score:.3f} {chunk_id}")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--model", default=S.DEFAULT_MODEL, help="must be the model used by index.py")
    parser.add_argument("-k", type=int, default=max(CUTOFFS), help="results fetched per question")
    parser.add_argument("--same-language", action="store_true", help="search only chunks in the question's language")
    parser.add_argument("--questions", type=Path, default=QUESTIONS)
    parser.add_argument("--save", action="store_true", help="write the summary to backend/eval/last_run.json")
    args = parser.parse_args()

    questions = [json.loads(line) for line in args.questions.read_text(encoding="utf-8").splitlines() if line]
    results = evaluate(S.connect(), S.load_model(args.model), questions, args.k, args.same_language, args.model)
    summary = report(results)

    if args.save:
        out = HERE / "last_run.json"
        out.write_text(json.dumps({"model": args.model, "same_language": args.same_language, "k": args.k,
                                   "summary": summary, "results": results}, ensure_ascii=False, indent=2),
                       encoding="utf-8")
        print(f"\nSaved to {out}")


if __name__ == "__main__":
    main()