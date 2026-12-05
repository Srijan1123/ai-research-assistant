import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# Any OpenAI-compatible provider works (OpenAI, Gemini, Groq, DeepSeek, Ollama...)
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_BASE_URL = os.getenv("LLM_BASE_URL") or None
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "")
MAX_RESULTS_PER_QUERY = int(os.getenv("MAX_RESULTS_PER_QUERY", "5"))
DEDUPE_THRESHOLD = float(os.getenv("DEDUPE_THRESHOLD", "0.8"))
MAX_REVISIONS = int(os.getenv("MAX_REVISIONS", "1"))
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", "outputs"))
