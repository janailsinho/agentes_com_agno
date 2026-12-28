from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

from agno.db.sqlite import SqliteDb
from agno.os import AgentOS
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent


def load_agent(filename: str):
    """Carrega o objeto `agent` de arquivos cujo nome começa com números."""
    file_path = BASE_DIR / filename
    spec = spec_from_file_location(file_path.stem, file_path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.agent


researcher_agent = load_agent("1.1.researcher.py")
analista_agent = load_agent("1.2.analista.py")
own_tools_agent = load_agent("1.3.own_tools.py")
rag_carros_agent = load_agent("1.4.rag_carros_eletricos.py")
memory_agent = load_agent("1.5.memory.py")

agent_os = AgentOS(
    name="Agno Curso Playground",
    db=SqliteDb(db_file="tmp/agents.db"),
    agents=[
        researcher_agent,
        analista_agent,
        own_tools_agent,
        rag_carros_agent,
        memory_agent,
    ],
)

app = agent_os.get_app()

# Habilita Private Network Access (CORS) para que https://os.agno.com consiga acessar http://localhost:7777 no Chrome
for middleware in app.user_middleware:
    if "allow_origins" in middleware.kwargs or "origin_policy" in middleware.kwargs:
        middleware.kwargs["allow_private_network"] = True
app.middleware_stack = None

if __name__ == "__main__":
    agent_os.serve(app="playground:app", reload=True)


