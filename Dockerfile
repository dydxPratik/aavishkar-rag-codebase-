# Stage 1: Build React Observability UI
FROM node:20-slim AS frontend-builder
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json* ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# Stage 2: Python FastAPI + ML Runtime
FROM python:3.12-slim
WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HUB_DISABLE_SYMLINKS_WARNING=1 \
    PORT=8000

RUN pip install --no-cache-dir uv

COPY pyproject.toml uv.lock* README.md ./
RUN uv pip install --system --no-cache --extra-index-url https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match .

COPY src/ ./src/
COPY run_server.py ./
COPY --from=frontend-builder /app/frontend/dist ./frontend/dist

# Pre-cache embedding & reranker models so container startup is fast
RUN python -c "from src.ingestion.indexer import get_embedding_model; from src.retrieval.hybrid_retriever import get_reranker; get_embedding_model(); get_reranker()"

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "src.api.server:app", "--host", "0.0.0.0", "--port", "8000"]
