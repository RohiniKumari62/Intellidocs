"""Streams an answer from any OpenAI-compatible service."""
import json
import logging
from collections.abc import Iterator

import httpx

from app.config import settings

log = logging.getLogger("intellidocs")
_http = httpx.Client(timeout=httpx.Timeout(60, connect=10))


class AnswerUnavailable(Exception):
    """The message is shown to the person who asked."""


def stream_answer(messages: list[dict]) -> Iterator[str]:
    headers = {"Authorization": f"Bearer {settings.llm_api_key}"} if settings.llm_api_key else {}
    body = {"model": settings.llm_model, "messages": messages, "temperature": 0.1, "max_tokens": 1500, "stream": True}
    try:
        with _http.stream(
            "POST", f"{settings.llm_base_url.rstrip('/')}/chat/completions", json=body, headers=headers
        ) as response:
            if response.status_code == 429:
                raise AnswerUnavailable("The AI service is busy right now. Wait a minute, then ask again.")
            if response.status_code != 200:
                detail = response.read()[:300].decode(errors="replace")
                log.error("AI service returned %s: %s", response.status_code, detail)
                raise AnswerUnavailable("The AI service couldn't answer. Try again shortly.")
            for line in response.iter_lines():
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    return
                choices = json.loads(data).get("choices") or [{}]
                if text := (choices[0].get("delta") or {}).get("content"):
                    yield text
    except (httpx.HTTPError, json.JSONDecodeError) as error:
        log.error("AI service failed: %s", type(error).__name__)
        raise AnswerUnavailable("The AI service couldn't be reached. Try again shortly.") from error
