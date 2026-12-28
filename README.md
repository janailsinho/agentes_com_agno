# Agentes com Agno (AgentOS + FastAPI + Agent UI + Streamlit)

Projeto completo de agentes de IA construídos com **Agno 3.2**, **Groq**, **FastAPI (AgentOS)**, **ChromaDB (RAG)**, **SQLite (Histórico e Memória)**, **Agent UI (Next.js)** e **Streamlit**, pronto para deploy no **Render**.

## Agentes incluídos

| Arquivo | Agente | Recursos |
| --- | --- | --- |
| `0.llm_call.py` | Chamada direta ao LLM | Exemplo básico com Groq |
| `1.1.researcher.py` | Pesquisador Web | Busca na web com `TavilyTools` + histórico |
| `1.2.analista.py` | Analista Financeiro | Cotações e dados com `YFinanceTools` + histórico |
| `1.3.own_tools.py` | Pesquisador Clima (Tools Próprias) | `TavilyTools` + função Python customizada (`celsius_to_fh`) |
| `1.4.rag_carros_eletricos.py` | Especialista em Carros Elétricos (RAG) | Busca semântica em `carros_eletricos.pdf` com `ChromaDb` + `FastEmbedEmbedder` (`minishlab/potion-base-8M`) |
| `1.5.memory.py` | Assistente com Memória | `MemoryManager` persistindo fatos do usuário entre diferentes sessões |

## Arquitetura do projeto

- **`api.py` (Backend Unificado):** `AgentOS` montado sobre `FastAPI`, expondo:
  - Rotas nativas do **AgentOS** (`/health`, `/config`, `/agents`, `/sessions`, `/memories`, `/docs`) para o Control Plane UI (`https://os.agno.com`), **Agent UI** e **Streamlit**.
  - Rotas simplificadas `/api/agents` e `/api/agents/{agent_id}/chat` (protegidas opcionalmente via `API_KEY`).
- **`agent-ui/` (Frontend Next.js):** interface oficial **Agent UI** conectada à API no Render (`https://agentes-com-agno.onrender.com`).
- **`streamlit_app.py` (Frontend Streamlit):** interface de chat em tema escuro com streaming SSE em tempo real, visualização de chamadas de ferramentas (`Executando ...`), seletor de agentes e suporte a sessões/memória.
- **`Dockerfile` / `Dockerfile.streamlit` / `render.yaml`:** configuração completa para deploy da API e do Streamlit no Render.

## Configuração local

1. Copie o arquivo de exemplo e preencha suas chaves (**nunca faça commit do `.env`**):
   ```bash
   cp .env.example .env
   ```
2. Instale as dependências Python (com `uv`):
   ```bash
   uv sync
   ```
3. *(Opcional)* Instale as dependências do Agent UI:
   ```bash
   cd agent-ui && npm install
   ```

## Como executar localmente

### 1. Backend — API FastAPI + AgentOS (porta `8000`)
```bash
.venv/bin/python api.py
```
- Swagger UI: `http://localhost:8000/docs`
- Healthcheck: `http://localhost:8000/health`
- Control Plane UI: conecte `http://localhost:8000` em `https://os.agno.com`

### 2. Frontend — Streamlit (porta `8501`)
```bash
.venv/bin/streamlit run streamlit_app.py
```
- Acesse `http://localhost:8501` (já aponta para a API no Render por padrão, ou altere na barra lateral).

### 3. Frontend — Agent UI / Next.js (porta `3000`)
```bash
cd agent-ui
npm run dev
```
- Acesse `http://localhost:3000`

## Deploy no Render

### API (`Dockerfile`)
- **Runtime:** Docker (`./Dockerfile`)
- **Health Check Path:** `/health`
- **Variáveis de ambiente:** `GROQ_API_KEY`, `TAVILY_API_KEY`, `CORS_ORIGINS` (e opcionalmente `API_KEY` / `OS_SECURITY_KEY`).
- **URL em produção:** `https://agentes-com-agno.onrender.com`

### Frontend Streamlit (`Dockerfile.streamlit`)
- **Runtime:** Docker (`./Dockerfile.streamlit`)
- **Health Check Path:** `/_stcore/health`
- **Variáveis de ambiente:** `AGENT_OS_URL=https://agentes-com-agno.onrender.com`

### Blueprint automático
O arquivo `render.yaml` já declara ambos os serviços (`agentes-com-agno-api` e `agentes-com-agno-streamlit`) para deploy integrado no Render.
