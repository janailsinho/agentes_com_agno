from pathlib import Path

from agno.agent import Agent
from agno.db.sqlite import SqliteDb
from agno.memory import MemoryManager
from agno.models.groq import Groq
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent
DB = SqliteDb(db_file=str(BASE_DIR / "tmp" / "agents.db"))

memory_manager = MemoryManager(
    model=Groq(id="openai/gpt-oss-120b"),
    db=DB,
    add_memories=True,
    update_memories=True,
    delete_memories=True,
    memory_capture_instructions=(
        "Capture fatos importantes sobre o usuário, como nome, profissão, cidade, "
        "gostos pessoais, hobbies, projetos em que está trabalhando e preferências."
    ),
)

agent = Agent(
    name="Assistente com Memória",
    model=Groq(id="openai/gpt-oss-120b"),
    db=DB,
    memory_manager=memory_manager,
    update_memory_on_run=True,  # Extrai e salva memórias automaticamente a cada interação
    add_memories_to_context=True,  # Injeta as memórias salvas do usuário no contexto
    add_history_to_context=True,
    num_history_runs=5,
    instructions=[
        "Responda sempre em português.",
        "Use as memórias que você já conhece sobre o usuário para personalizar suas respostas de forma natural.",
    ],
    debug_mode=True,
)

if __name__ == "__main__":
    user_id = "janailson"

    print("\n--- SESSÃO 1: Apresentando informações ao agente ---")
    agent.print_response(
        "Olá! Meu nome é Janailson, moro em Pernambuco e estou estudando Agno com Python.",
        user_id=user_id,
        session_id="sessao-memoria-1",
    )

    print("\n--- SESSÃO 2 (Nova conversa!): Verificando se a memória persistiu entre sessões ---")
    agent.print_response(
        "O que você sabe sobre mim?",
        user_id=user_id,
        session_id="sessao-memoria-2",
    )

    print("\n--- MEMÓRIAS SALVAS NO BANCO ---")
    for mem in agent.get_user_memories(user_id=user_id):
        print(f"- {mem.memory} (tópicos: {mem.topics})")
