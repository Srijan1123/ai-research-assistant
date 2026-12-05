import json
import re

from openai import OpenAI

from app import config

_client: OpenAI | None = None


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        if not config.LLM_API_KEY:
            raise RuntimeError("LLM_API_KEY is not set")
        _client = OpenAI(api_key=config.LLM_API_KEY, base_url=config.LLM_BASE_URL)
    return _client


def chat(system: str, user: str, temperature: float = 0.2) -> str:
    resp = _get_client().chat.completions.create(
        model=config.LLM_MODEL,
        temperature=temperature,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
    )
    return resp.choices[0].message.content or ""


def chat_json(system: str, user: str) -> dict:
    text = chat(system + "\nReturn ONLY valid JSON. No markdown fences, no commentary.", user, 0.1)
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError(f"LLM did not return JSON: {text[:200]}")
    return json.loads(text[start : end + 1])
