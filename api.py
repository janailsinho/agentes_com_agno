import asyncio
import os
from contextlib import asynccontextmanager
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from typing import Optional
from uuid import uuid4

from agno.db.sqlite import SqliteDb
from agno.os import AgentOS
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException, status
from pydantic import BaseModel, Field

load_dotenv()

BASE_DIR = Path(__file__).parent


def load_module(filename: str):
    """Carrega um módulo Python a partir do nome do arquivo (suporta nomes iniciados com números)."""
    file_path = BASE_DIR / filename
    spec = spec_from_file_location(file_path.stem, file_path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


researcher_mod = load_module("1.1.researcher.py")
analista_mod = load_module("1.2.analista.py")
own_tools_mod = load_module("1.3.own_tools.py")
rag_carros_mod = load_module("1.4.rag_carros_eletricos.py")
memory_mod = load_module("1.5.memory.py")

AGENTS = {
    "researcher": researcher_mod.agent,
    "analista": analista_mod.agent,
    "clima": own_tools_mod.agent,
    "rag-carros": rag_carros_mod.agent,
    "memory": memory_mod.agent,
}


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Indexa o PDF em segundo plano para não atrasar o healthcheck de deploy (Render/Railway)."""
    async def _warm_rag():
        try:
            await asyncio.to_thread(rag_carros_mod.index_pdf)
        except Exception as exc:
            print(f"[RAG] Aviso ao indexar PDF em segundo plano: {exc}")

    task = asyncio.create_task(_warm_rag())
    try:
        yield
    finally:
        if not task.done():
            task.cancel()


# App FastAPI base com as rotas customizadas para "Your app" (/api/*)
base_app = FastAPI(
    title="Agno Curso API (AgentOS + Custom API)",
    description=(
        "Servidor unificado seguindo a arquitetura AgentOS: "
        "rotas /api/* simplificadas para o seu app + rotas nativas do AgentOS para o Control Plane UI (os.agno.com)."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


def verify_api_key(x_api_key: Optional[str] = Header(default=None)):
    """Valida a chave de API nas rotas /api/* caso a variável API_KEY esteja configurada."""
    expected_key = os.getenv("API_KEY")
    if expected_key and x_api_key != expected_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key inválida ou ausente no header X-API-Key.",
        )


class AgentInfo(BaseModel):
    id: str
    name: str
    model: Optional[str] = None
    has_knowledge: bool = False
    has_memory: bool = False


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, description="Mensagem enviada para o agente.")
    session_id: Optional[str] = Field(
        default=None,
        description="ID da sessão para manter o histórico da conversa. Se omitido, gera um novo.",
    )
    user_id: Optional[str] = Field(
        default=None,
        description="ID do usuário (usado pelo agente com Memória para lembrar fatos entre sessões).",
    )


class ChatResponse(BaseModel):
    agent_id: str
    agent_name: str
    session_id: str
    user_id: Optional[str] = None
    response: str


@base_app.get(
    "/api/agents",
    response_model=list[AgentInfo],
    tags=["Custom API (Your App)"],
    dependencies=[Depends(verify_api_key)],
)
def list_custom_agents():
    """Lista todos os agentes disponíveis nas rotas simplificadas /api/*."""
    return [
        AgentInfo(
            id=agent_id,
            name=agent.name or agent_id,
            model=getattr(agent.model, "id", None),
            has_knowledge=agent.knowledge is not None,
            has_memory=bool(agent.update_memory_on_run or agent.memory_manager is not None),
        )
        for agent_id, agent in AGENTS.items()
    ]


@base_app.post(
    "/api/agents/{agent_id}/chat",
    response_model=ChatResponse,
    tags=["Custom API (Your App)"],
    dependencies=[Depends(verify_api_key)],
)
async def chat_with_agent(agent_id: str, payload: ChatRequest):
    """Envia uma mensagem para o agente escolhido e retorna a resposta."""
    agent = AGENTS.get(agent_id)
    if agent is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agente '{agent_id}' não encontrado. Disponíveis: {list(AGENTS.keys())}",
        )

    session_id = payload.session_id or str(uuid4())

    try:
        run_output = await asyncio.to_thread(
            agent.run,
            payload.message,
            session_id=session_id,
            user_id=payload.user_id,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Erro ao executar o agente '{agent_id}': {exc}",
        ) from exc

    content = run_output.content if run_output and run_output.content is not None else ""
    return ChatResponse(
        agent_id=agent_id,
        agent_name=agent.name or agent_id,
        session_id=session_id,
        user_id=payload.user_id,
        response=str(content),
    )


# Monta o AgentOS sobre o base_app, preservando as rotas nativas do Control Plane (os.agno.com)
default_cors_origins = ["http://localhost:3000", "http://127.0.0.1:3000"]
extra_cors_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "").split(",")
    if origin.strip() and origin.strip() != "*"
]
cors_origins = list(dict.fromkeys(default_cors_origins + extra_cors_origins))

agent_os = AgentOS(
    name="Agno Curso API",
    db=SqliteDb(db_file=str(BASE_DIR / "tmp" / "agents.db")),
    agents=list(AGENTS.values()),
    base_app=base_app,
    on_route_conflict="preserve_agentos",
    cors_allowed_origins=cors_origins,
)

app = agent_os.get_app()

# Habilita Private Network Access (CORS) para que https://os.agno.com consiga acessar localhost no Chrome
for middleware in app.user_middleware:
    if "allow_origins" in middleware.kwargs or "origin_policy" in middleware.kwargs:
        middleware.kwargs["allow_private_network"] = True
app.middleware_stack = None


if __name__ == "__main__":
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    agent_os.serve(app="api:app", host=host, port=port, reload=False)
