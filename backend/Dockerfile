FROM python:3.12-slim

WORKDIR /app

# CPU-only PyTorch (the default Linux wheel is ~2 GB of GPU code we do not need)
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu

COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

COPY backend backend
# data/chunks.jsonl is not in git: rebuild it from the extracted texts (committed in data/extracted)
COPY data/extracted data/extracted
RUN python backend/app/ingest/chunk.py

EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--app-dir", "backend/app"]