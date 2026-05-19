"""Thin client for an OpenAI-compatible local LLM (Ollama, LM Studio, etc.)."""
from __future__ import annotations
import json
import os
import re
from typing import Any, Dict
import httpx
from dotenv import load_dotenv

load_dotenv()

LLM_BASE_URL = os.getenv("LLM_BASE_URL", "http://localhost:11434/v1")
LLM_API_KEY = os.getenv("LLM_API_KEY", "ollama")
LLM_MODEL = os.getenv("LLM_MODEL", "llama3.1:8b")


class LLMError(Exception):
    pass


async def chat(system: str, user: str, temperature: float = 0.2, timeout: float = 120.0) -> str:
    """Single-turn chat completion against the local LLM."""
    url = f"{LLM_BASE_URL.rstrip('/')}/chat/completions"
    payload = {
        "model": LLM_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": temperature,
        "stream": False,
    }
    headers = {"Authorization": f"Bearer {LLM_API_KEY}"}
    async with httpx.AsyncClient(timeout=timeout) as client:
        try:
            r = await client.post(url, json=payload, headers=headers)
            r.raise_for_status()
        except httpx.HTTPError as e:
            raise LLMError(f"LLM request failed: {e}") from e
        data = r.json()
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError) as e:
        raise LLMError(f"Unexpected LLM response: {data}") from e


def extract_json(text: str) -> Dict[str, Any]:
    """Extract the first JSON object from an LLM response, tolerant of code fences."""
    fence = re.search(r"```(?:json)?\s*(\{.*?\}|\[.*?\])\s*```", text, re.DOTALL)
    if fence:
        candidate = fence.group(1)
    else:
        # Fallback: first {...} block
        m = re.search(r"(\{.*\}|\[.*\])", text, re.DOTALL)
        if not m:
            raise LLMError(f"No JSON found in LLM output: {text[:200]}")
        candidate = m.group(1)
    try:
        return json.loads(candidate)
    except json.JSONDecodeError as e:
        raise LLMError(f"Invalid JSON from LLM: {e}\n---\n{candidate[:500]}") from e
