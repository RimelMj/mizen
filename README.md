# Mizen · مِيزان

**Ask a question about Tunisian investment law, in French or Arabic, and get an answer drawn only from the official texts, with every claim linked to the article it comes from.**

Mizen ("balance" in Arabic) is a retrieval-augmented generation (RAG) assistant. It searches the investment law, the tax-incentives law and their implementing decree, then has a language model answer from the articles it found, and only from them. If the texts don't cover the question, it says so instead of guessing.

![Mizen home page](docs/screenshots/home.png)

## Screenshots

| Answer in French | Answer in Arabic |
| --- | --- |
| ![A French question about foreign executives, answered from Article 6 of law 2016-71, with the cited article expanded below](docs/screenshots/answer-fr.png) | ![An Arabic question about arbitration with the State, answered right to left from articles 24 and 25 of law 2016-71](docs/screenshots/answer-ar.png) |

Citations such as **1** are clickable: they scroll to the article, which opens to show the exact legal text. The articles the answer doesn't cite are listed under "Autres articles consultés", so you can see everything the model was given.

## How it works

```mermaid
flowchart LR
    Q[Question<br/>FR or AR] --> E[Embed with<br/>BGE-M3]
    E --> S[Search Qdrant<br/>210 article chunks]
    S --> D[Keep one language<br/>per article, top k]
    D --> L[LLM answers from<br/>numbered sources only]
    L --> A[Answer with<br/>citations]
```

1. **Ingest** (`backend/app/ingest/`): `extract.py` cleans the text of the PDFs, `chunk.py` splits it into one chunk per article (long articles in parts), and `index.py` embeds every chunk with the multilingual [BGE-M3](https://huggingface.co/BAAI/bge-m3) model and stores it in [Qdrant](https://qdrant.tech/).
2. **Retrieve** (`search.py`): the question is embedded the same way. Since every article exists in French and Arabic, a French question can find the Arabic version and vice versa; Mizen keeps the better-scoring language of each article so the slots go to different articles.
3. **Generate** (`generate.py`): the retrieved articles are sent as numbered sources. The model must answer in the language of the question, cite every claim as `[n]`, and refuse when the sources don't contain the answer. The provider is a setting: Groq, xAI (Grok) or Anthropic (Claude).
4. **Serve**: a FastAPI endpoint, `POST /ask`, and an Angular frontend that turns the `[n]` markers into clickable citations (no raw HTML is ever injected).

### Sources

| Text | Languages |
| --- | --- |
| Loi n° 2016-71 du 30 septembre 2016, portant loi de l'investissement | FR, AR |
| Loi n° 2017-8 du 14 février 2017, portant refonte du dispositif des avantages fiscaux | FR, AR |
| Décret gouvernemental n° 2017-390 du 9 mars 2017 | FR, AR |

Download links, versions and notes are in [SOURCES.md](SOURCES.md).

## Retrieval quality

`backend/eval/evaluate.py` runs 48 test questions (24 French, 24 Arabic), each with the article that answers it, and checks where that article lands in the results.

| Questions | Right article 1st | In top 3 | In top 5 | MRR |
| --- | --- | --- | --- | --- |
| All (48) | 81.2% | 95.8% | 100% | 0.888 |
| French (24) | 79.2% | 95.8% | 100% | 0.878 |
| Arabic (24) | 83.3% | 95.8% | 100% | 0.897 |

MRR is the mean of 1/rank of the first correct result: 1.0 would mean always first. Full results are in [`backend/eval/last_run.json`](backend/eval/last_run.json).

## Run it

### With Docker (recommended)

You need [Docker](https://docs.docker.com/get-docker/) and an API key for one LLM provider ([Groq](https://console.groq.com/keys) has a free tier).

```bash
git clone https://github.com/RimelMj/mizen.git
cd mizen
cp backend/.env.example .env        # then set MIZEN_LLM_PROVIDER and its API key

docker compose up -d qdrant
docker compose --profile tools run --rm indexer   # embeds the 210 chunks into Qdrant, once
docker compose up -d                              # API and frontend
```

Open **http://localhost:4200**. The API docs are at http://localhost:8000/docs.

The first start downloads the BGE-M3 model (about 2.3 GB) into a Docker volume, so it can take a while. Later starts reuse it. If you already have the model in your local Hugging Face cache, you can copy it into the `hf_cache` volume instead.

### Without Docker

You need Python 3.12, Node 22, and Qdrant running (`docker run -p 6333:6333 qdrant/qdrant` is the easiest way).

```bash
# backend
python -m venv backend/.venv
backend/.venv/Scripts/activate          # Windows; on macOS/Linux: source backend/.venv/bin/activate
pip install -r backend/requirements.txt
cp backend/.env.example .env            # then set the provider and its key

python backend/app/ingest/chunk.py      # data/extracted/*.json -> data/chunks.jsonl
python backend/app/ingest/index.py      # embed the chunks into Qdrant
uvicorn main:app --reload --app-dir backend/app

# frontend, in a second terminal
cd frontend
npm install
npm start                               # http://localhost:4200
```

The extracted texts are committed in `data/extracted/`, so you don't need the original PDFs. To redo extraction, download them as listed in [SOURCES.md](SOURCES.md) into `data/raw/` and run `python backend/app/ingest/extract.py`.

Other useful commands:

```bash
python backend/app/search.py "Quelle proportion de cadres étrangers ?" -k 3   # search only, no LLM
python backend/app/generate.py "هل يمكن اللجوء إلى التحكيم؟"                  # full answer in the terminal
python backend/eval/evaluate.py                                               # retrieval metrics
cd frontend && npx ng test --watch=false                                      # frontend tests
```

## Configuration

Settings go in `.env` at the repo root. See [`backend/.env.example`](backend/.env.example).

| Variable | Default | Purpose |
| --- | --- | --- |
| `MIZEN_LLM_PROVIDER` | `xai` | `groq`, `xai` or `anthropic` |
| `GROQ_API_KEY` / `XAI_API_KEY` / `ANTHROPIC_API_KEY` | | key for the chosen provider |
| `MIZEN_LLM_MODEL` | `openai/gpt-oss-120b` (Groq), `grok-4-1-fast` (xAI), `claude-sonnet-5-5` (Anthropic) | model that writes the answer |
| `QDRANT_URL` | `http://localhost:6333` | vector database |
| `MIZEN_MIN_SCORE` | `0` | drop retrieved chunks scoring below this |
| `MIZEN_CORS_ORIGINS` | `http://localhost:4200` | origins allowed to call the API |
| `HF_TOKEN` | | optional, faster model downloads |

## Project layout

```
backend/
  app/
    ingest/      extract.py, chunk.py, index.py
    search.py    embed a question and query Qdrant
    generate.py  prompt, LLM providers, answer_question()
    main.py      FastAPI app: POST /ask, GET /health
  eval/          test questions and evaluate.py
  Dockerfile
data/
  extracted/     cleaned text of each law, one JSON per document
frontend/        Angular app
docker-compose.yml
SOURCES.md       where every legal text comes from
```

## Limits

Mizen gives legal information, not legal advice. Answers come from three texts only and may miss later amendments; always check the official text in the *Journal Officiel de la République Tunisienne* (JORT).
