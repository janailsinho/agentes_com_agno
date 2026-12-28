from agno.agent import Agent
from agno.db.sqlite import SqliteDb
from agno.models.groq import Groq
from agno.tools.yfinance import YFinanceTools
from dotenv import load_dotenv

load_dotenv()

agent = Agent(
    name="Analista Financeiro",
    model=Groq(id="openai/gpt-oss-safeguard-20b"),  # Ou o ID do modelo liberado na sua conta da Groq
    tools=[YFinanceTools()],
    db=SqliteDb(db_file="tmp/agents.db"),
    add_history_to_context=True,
    num_history_runs=5,
    debug_mode=True,
)

if __name__ == "__main__":
    agent.print_response("Use suas ferramentas para pesquisar as informações financeiras e cotação da ação da Petrobras")
