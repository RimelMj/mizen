"""Day 5: embed every chunk and store the vectors in Qdrant.

Usage (from the repo root, with the virtualenv active and Qdrant running in Docker):
    python backend/app/ingest/index.py
    python backend/app/ingest/index.py --model intfloat/multilingual-e5-small   # lighter model
    python backend/app/ingest/index.py --limit 20     # index only 20 chunks, to test quickly

Input : data/chunks.jsonl (written by chunk.py)
Output: a Qdrant collection called "mizen_articles", one point per chunk:
          vector  = the embedding of the chunk's embed_text
          payload = the chunk's metadata and its text (everything except embed_text)

The Qdrant address comes from QDRANT_URL (in .env or the environment), by default
http://localhost:6333. QDRANT_URL=":memory:" runs Qdrant inside this process, without
Docker: handy to test, but nothing is kept once the script ends.
"""

import argparse
import json
import os
import uuid
from pathlib import Path

from dotenv import load_dotenv
from qdrant_client import QdrantClient, models

ROOT = Path(__file__).resolve().parents[3]
CHUNKS_FILE = ROOT / "data" / "chunks.jsonl"
COLLECTION = "mizen_articles"
DEFAULT_MODEL = "BAAI/bge-m3"  # multilingual (French and Arabic), 1024 dimensions
BATCH_SIZE = 16
MAX_TOKENS = 1024  # our longest chunk is about 700 tokens; bge-m3 would accept 8192

# Questions used at the end to check that the index returns something sensible.
SMOKE_QUERIES = [
    "Quels sont les avantages fiscaux pour un investissement dans une zone de développement régional ?",
    "ما هي الامتيازات الجبائية للاستثمار في مناطق التنمية الجهوية؟",
]


def load_chunks(limit: int | None) -> list[dict]:
    if not CHUNKS_FILE.exists():
        raise SystemExit(f"{CHUNKS_FILE} not found: run chunk.py first")
    lines = CHUNKS_FILE.read_text(encoding="utf-8").splitlines()
    chunks = [json.loads(line) for line in lines]
    return chunks[:limit] if limit else chunks


def load_model(name: str):
    # Imported here because it is slow (it loads PyTorch) and the rest does not need it.
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(name)
    model.max_seq_length = MAX_TOKENS
    return model


def prefixes(model_name: str) -> tuple[str, str]:
    """(document prefix, query prefix). The e5 models were trained with these markers;
    bge-m3 needs none."""
    return ("passage: ", "query: ") if "e5" in model_name.lower() else ("", "")


def embed(model, texts: list[str], prefix: str = "") -> list[list[float]]:
    # normalize_embeddings=True gives vectors of length 1, so cosine similarity and the
    # dot product are the same number.
    vectors = model.encode(
        [prefix + text for text in texts],
        batch_size=BATCH_SIZE,
        normalize_embeddings=True,
        show_progress_bar=len(texts) > BATCH_SIZE,
    )
    return vectors.tolist()


def connect() -> QdrantClient:
    load_dotenv(ROOT / ".env")
    url = os.getenv("QDRANT_URL", "http://localhost:6333")
    if url == ":memory:":
        return QdrantClient(":memory:")
    client = QdrantClient(url=url)
    try:
        client.get_collections()
    except Exception as error:  # connection refused, Docker not running...
        raise SystemExit(f"Cannot reach Qdrant at {url}: {error}\nIs the Docker container running?")
    return client


def point_id(chunk: dict) -> str:
    """Qdrant ids must be integers or UUIDs. A UUID derived from the chunk id is the same on
    every run, so indexing twice replaces the points instead of duplicating them."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, chunk["id"]))


def create_collection(client: QdrantClient, dimension: int) -> None:
    if client.collection_exists(COLLECTION):
        client.delete_collection(COLLECTION)
    client.create_collection(
        COLLECTION,
        vectors_config=models.VectorParams(size=dimension, distance=models.Distance.COSINE),
    )
    # Indexes on the fields we will filter on ("only Arabic", "only law 2016-71").
    for field in ("language", "doc_id"):
        client.create_payload_index(COLLECTION, field, models.PayloadSchemaType.KEYWORD)


def index_chunks(client: QdrantClient, model, chunks: list[dict], doc_prefix: str) -> None:
    for start in range(0, len(chunks), 64):
        batch = chunks[start : start + 64]
        vectors = embed(model, [chunk["embed_text"] for chunk in batch], doc_prefix)
        client.upsert(
            COLLECTION,
            points=[
                models.PointStruct(
                    id=point_id(chunk),
                    vector=vector,
                    payload={key: value for key, value in chunk.items() if key != "embed_text"},
                )
                for chunk, vector in zip(batch, vectors)
            ],
        )
        print(f"  indexed {min(start + 64, len(chunks))}/{len(chunks)}")


def smoke_test(client: QdrantClient, model, query_prefix: str) -> None:
    print("\nSmoke test: the 3 closest chunks for each question")
    for question in SMOKE_QUERIES:
        vector = embed(model, [question], query_prefix)[0]
        hits = client.query_points(COLLECTION, query=vector, limit=3, with_payload=True).points
        print(f"\n  {question}")
        for hit in hits:
            print(f"    {hit.score:.3f}  {hit.payload['reference'][:110]}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"sentence-transformers model (default {DEFAULT_MODEL})")
    parser.add_argument("--limit", type=int, help="index only the first N chunks")
    parser.add_argument("--no-smoke", action="store_true", help="skip the test questions")
    args = parser.parse_args()

    chunks = load_chunks(args.limit)
    print(f"{len(chunks)} chunks to index with {args.model}")
    doc_prefix, query_prefix = prefixes(args.model)

    model = load_model(args.model)
    client = connect()
    dimension = model.get_sentence_embedding_dimension()
    create_collection(client, dimension)
    index_chunks(client, model, chunks, doc_prefix)

    stored = client.count(COLLECTION, exact=True).count
    print(f"\nCollection '{COLLECTION}': {stored} points of {dimension} dimensions")
    if stored != len(chunks):
        raise SystemExit(f"Expected {len(chunks)} points, Qdrant has {stored}")
    if not args.no_smoke:
        smoke_test(client, model, query_prefix)


if __name__ == "__main__":
    main()