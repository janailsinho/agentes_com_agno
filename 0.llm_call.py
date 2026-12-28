from agno.models.groq import Groq
from agno.models.message import Message
from dotenv import load_dotenv

load_dotenv()

model = Groq(id="openai/gpt-oss-safeguard-20b")

if __name__ == "__main__":
    msg = Message(
        role="user",
        content=[{"type": "text", "text": "Olá, meu nome é Janailson"}]
    )

    response = model.response([msg])
    print(response)


