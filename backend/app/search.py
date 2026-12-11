"""Day 6: search the index with a question.

Usage (from the repo root, with Qdrant running and index.py already executed):
    python backend/app/search.py "Quelle proportion de cadres étrangers une entreprise peut-elle recruter ?"
    python backend/app/search.py "ما هي نسبة الإطارات الأجنبية؟" -k 3
    python backend/app/search.py "arbitrage investisseur étranger" --lang fr    # only French chunks
    python backend/app/search.py "..." --full                                    # whole article text
"""

import argparse
import sys
from pathlib import Path

from qdrant_client import models

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so that "ingest" is found
from ingest.index import COLLECTION, DEFAULT_MODEL, connect, embed, load_model, prefixes  # noqa: E402,F401


def search(client, model, question: str, k: int = 5, language: str | None = None,
           model_name: str = DEFAULT_MODEL) -> list[dict]:
    """The k chunks closest in meaning to the question, best first. Each result is the
    chunk's payload plus its similarity "score" (1.0 = identical direction)."""
    query_prefix = prefixes(model_name)[1]
    vector = embed(model, [question], query_prefix)[0]
    only_language = None
    if language:
        only_language = models.Filter(
            must=[models.FieldCondition(key="language", match=models.MatchValue(value=language))]
        )
    hits = client.query_points(
        COLLECTION, query=vector, limit=k, query_filter=only_language, with_payload=True
    ).points
    return [{"score": hit.score, **hit.payload} for hit in hits]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("question")
    parser.add_argument("-k", type=int, default=5, help="number of results (default 5)")
    parser.add_argument("--lang", choices=["fr", "ar"], help="search only chunks in this language")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="must be the model used by index.py")
    parser.add_argument("--full", action="store_true", help="print the whole text of each result")
    args = parser.parse_args()

    results = search(connect(), load_model(args.model), args.question, args.k, args.lang, args.model)
    for rank, hit in enumerate(results, start=1):
        print(f"\n{rank}. score {hit['score']:.3f}  [{hit['id']}]  pages {hit['page_start']}-{hit['page_end']}")
        print(f"   {hit['reference']}")
        if hit["section"]:
            print(f"   {hit['section']}")
        text = hit["text"] if args.full else " ".join(hit["text"].split())[:220] + "..."
        print(f"   {text}")


if __name__ == "__main__":
    main()
