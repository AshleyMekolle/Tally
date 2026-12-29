import os

from dotenv import load_dotenv

load_dotenv()

for name in ("GROQ_API_KEY", "LANGSMITH_API_KEY", "LANGSMITH_TRACING", "LANGSMITH_PROJECT"):
    print(f"{name}: {'set' if os.getenv(name) else 'MISSING'}")