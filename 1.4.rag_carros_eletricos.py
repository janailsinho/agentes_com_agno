from pathlib import Path

from agno.agent import Agent
from agno.db.sqlite import SqliteDb
from agno.knowledge.embedder.fastembed import FastEmbedEmbedder
from agno.knowledge.knowledge import Knowledge
from agno.models.groq import Groq
from agno.vectordb.chroma import ChromaDb
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent
PDF_PATH = BASE_DIR / "carros_eletricos.pdf"
DB = SqliteDb(db_file=str(BASE_DIR / "tmp" / "agents.db"))

knowledge = Knowledge(
    name="Base de Conhecimento - Carros Elétricos",
    description="Artigo sobre a história, funcionamento, tipos, vantagens e desvantagens dos veículos elétricos.",
    contents_db=DB,
    vector_db=ChromaDb(
        collection="carros_eletricos",
        path=str(BASE_DIR / "tmp" / "chromadb"),
        persistent_client=True,
        embedder=FastEmbedEmbedder(
            id="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
            dimensions=384,
        ),
    ),
    max_results=3,
)

agent = Agent(
    name="Especialista em Carros Elétricos (RAG)",
    model=Groq(id="openai/gpt-oss-120b"),
    knowledge=knowledge,
    add_knowledge_to_context=True,
    search_knowledge=False,
    db=DB,
    add_history_to_context=True,
    num_history_runs=5,
    instructions=[
        "Responda sempre em português.",
        "Use o contexto recuperado da base de conhecimento (carros_eletricos.pdf) para responder às perguntas do usuário.",
        "Se a informação não estiver no contexto fornecido, informe claramente que não consta no documento.",
    ],
    debug_mode=True,
)


def index_pdf() -> None:
    """Indexa o PDF no ChromaDB caso ainda não esteja indexado."""
    knowledge.insert(
        name="Veículos Elétricos: Histórias e seus benefícios",
        path=str(PDF_PATH),
        skip_if_exists=True,
    )


if __name__ == "__main__":
    index_pdf()
    agent.print_response(
        "Segundo o documento, quem criou o primeiro carro elétrico brasileiro produzido em série e qual era o nome dele?"
    )
