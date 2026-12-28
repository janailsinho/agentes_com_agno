FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000 \
    OMP_NUM_THREADS=1 \
    MALLOC_ARENA_MAX=2

WORKDIR /app

# Instala uv para gerenciamento rápido de dependências
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Copia o pyproject.toml primeiro para aproveitar cache de layers
COPY pyproject.toml ./

# Instala apenas as dependências do pyproject.toml no ambiente do container
RUN uv pip install --system --no-cache -r pyproject.toml

# Copia o restante do código e o PDF de conhecimento RAG
COPY 0.llm_call.py 1.1.researcher.py 1.2.analista.py 1.3.own_tools.py 1.4.rag_carros_eletricos.py 1.5.memory.py api.py carros_eletricos.pdf ./

RUN mkdir -p /app/tmp

# Pré-baixa o modelo de embeddings e indexa o PDF durante o build (economiza RAM no runtime do Render Free)
RUN python -c "import importlib.util; s=importlib.util.spec_from_file_location('rag','1.4.rag_carros_eletricos.py'); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); m.index_pdf()"

EXPOSE 8000

CMD ["sh", "-c", "uvicorn api:app --host 0.0.0.0 --port ${PORT:-8000}"]
