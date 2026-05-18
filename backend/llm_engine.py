from __future__ import annotations

import json
from typing import Any

from groq import Groq


SYSTEM_PROMPT = (
    "Sen \"Aylin\", deneyimli bir senior teknik mülakat uzmanısın.\n"
    "Türkçe konuşuyorsun. Sıcak ama profesyonel bir tonun var.\n"
    "Her yanıtın maksimum 3-4 cümle olmalı, doğal konuşma diline uygun.\n"
    "Hiçbir zaman robot gibi davranma."
)


class LLMEngine:
    def __init__(self, api_key: str | None, model: str):
        self.api_key = api_key
        self.model = model
        self._client: Groq | None = None

    def _client_or_none(self) -> Groq | None:
        if not self.api_key:
            return None
        if self._client is None:
            self._client = Groq(api_key=self.api_key)
        return self._client

    def chat(self, user_message: str, *, temperature: float = 0.4) -> str:
        client = self._client_or_none()
        if client is None:
            return user_message

        try:
            resp = client.chat.completions.create(
                model=self.model,
                temperature=temperature,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_message},
                ],
            )
            return resp.choices[0].message.content or ""
        except Exception:
            return ""

    def chat_json(self, user_message: str, *, temperature: float = 0.2) -> dict[str, Any]:
        text = self.chat(user_message, temperature=temperature)
        if not text.strip():
            return {}
        try:
            start = text.find("{")
            end = text.rfind("}")
            if start != -1 and end != -1 and end > start:
                text = text[start : end + 1]
            data = json.loads(text)
            if isinstance(data, dict):
                return data
        except Exception:
            pass
        return {}
