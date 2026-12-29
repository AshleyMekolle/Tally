import os

from dotenv import load_dotenv

load_dotenv()

for name in (
    "GROQ_API_KEY",
    "LANGSMITH_API_KEY",
    "LANGSMITH_TRACING",
    "LANGSMITH_ENDPOINT",
    "LANGSMITH_AGENT_ID",
    "LANGSMITH_AGENT_ENVIRONMENT",
):
    print(f"{name}: {'set' if os.getenv(name) else 'MISSING'}")
