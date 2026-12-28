# Agentes com Agno (AgentOS + FastAPI + Agent UI)

Projeto completo de agentes de IA construídos com **Agno 3.2**, **Groq**, **FastAPI (AgentOS)**, **ChromaDB (RAG)**, **SQLite (Histórico e Memória)** e frontend **Agent UI (Next.js)**.

## Agentes incluídos

| Arquivo | Agente | Recursos |
| --- | --- | --- |
| `0.llm_call.py` | Chamada direta ao LLM | Exemplo básico com Groq |
| `1.1.researcher.py` | Pesquisador Web | Busca na web com `TavilyTools` + histórico |
| `1.2.analista.py` | Analista Financeiro | Cotações e dados com `YFinanceTools` + histórico |
| `1.3.own_tools.py` | Pesquisador Clima (Tools Próprias) | `TavilyTools` + função Python customizada (`celsius_to_fh`) |
| `1.4.rag_carros_eletricos.py` | Especialista em Carros Elétricos (RAG) | Busca semântica em `carros_eletricos.pdf` com `ChromaDb` + `FastEmbedEmbedder` multilíngue |
| `1.5.memory.py` | Assistente com Memória | `MemoryManager` persistindo fatos do usuário entre diferentes sessões |

## Configuração de ambiente

1. Copie o arquivo de exemplo e preencha suas chaves (nunca faça commit do `.env`):
   ```bash
   cp .env.example .env
   ```
2. Instale as dependências Python (usando `uv`):
   ```bash
   uv sync
   ```
3. Instale as dependências do frontend:
   ```bash
   cd agent-ui && npm install
   ```

## Como executar localmente

**1. Subir a API (AgentOS + FastAPI na porta `8000`):**
```bash
.venv/bin/python api.py
```
- Documentação Swagger: `http://localhost:8000/docs`
- Control Plane UI: conecte `http://localhost:8000` em `https://os.agno.com`

**2. Subir o frontend Agent UI (porta `3000`):**
```bash
cd agent-ui
npm run dev
```
- Acesse `http://localhost:3000`

## Deploy com Docker

```bash
docker build -t agentes-com-agno .
docker run -p 8000:8000 --env-file .env agentes-com-agno
```
