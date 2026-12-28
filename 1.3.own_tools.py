from agno.agent import Agent
from agno.db.sqlite import SqliteDb
from agno.models.groq import Groq
from agno.tools.tavily import TavilyTools
from dotenv import load_dotenv

load_dotenv()

def celsius_to_fh(temperatura_celsius: float) -> float:
    """
    Converte uma temperatura em graus Celsius para Fahrenheit.

    Args:
        temperatura_celsius (float): Temperatura em graus Celsius

    Returns:
        float: Temperatura convertida em graus Fahrenheit
    """
    return (temperatura_celsius * 9/5) + 32

agent = Agent(
    name="Pesquisador Clima (Tools Próprias)",
    model=Groq(id="openai/gpt-oss-safeguard-20b"),  # Ou o ID do modelo liberado na sua conta da Groq
    tools=[
        TavilyTools(),
        celsius_to_fh,
    ],
    db=SqliteDb(db_file="tmp/agents.db"),
    add_history_to_context=True,
    num_history_runs=5,
    debug_mode=True
)

if __name__ == "__main__":
    agent.print_response("Use suas ferramentas para pesquisar a temperatura de hoje em Porto Alegre e converta para Fahrenheit")
