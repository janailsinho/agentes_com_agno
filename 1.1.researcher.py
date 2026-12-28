from agno.agent import Agent
from agno.db.sqlite import SqliteDb
from agno.models.groq import Groq
from agno.tools.tavily import TavilyTools
from dotenv import load_dotenv

load_dotenv()

agent = Agent(
    name="Pesquisador Web",
    model=Groq(id="openai/gpt-oss-safeguard-20b"),  # Ou o modelo que estiver liberado na sua conta da Groq
    tools=[TavilyTools()],
    db=SqliteDb(db_file="tmp/agents.db"),
    add_history_to_context=True,
    num_history_runs=5,
)

if __name__ == "__main__":
    agent.print_response("Use suas ferramentas para pesquisar a temperatura de hoje em Recife")
