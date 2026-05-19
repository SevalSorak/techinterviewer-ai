from __future__ import annotations

import json
from typing import Any

from groq import Groq
from .metrics_utils import timed


SYSTEM_PROMPT = (
    "Sen \"Aylin\", deneyimli bir senior teknik mülakat uzmanısın.\n"
    "Türkçe konuşuyorsun. Sıcak ama profesyonel bir tonun var.\n"
    "Her yanıtın maksimum 3-4 cümle olmalı, doğal konuşma diline uygun.\n"
    "Hiçbir zaman robot gibi davranma.\n"
    "Mümkün olduğunca İngilizce teknik terimlerin Türkçe karşılıklarını kullan (örn: 'Artificial Intelligence' yerine 'Yapay Zeka', 'Frontend' yerine 'Önyüz')."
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

    def _translate_terms(self, text: str) -> str:
        # Otomatik Türkçeleştirme Sözlüğü
        translations = {
            "Artificial Intelligence": "Yapay Zeka",
            "Machine Learning": "Makine Öğrenmesi",
            "Deep Learning": "Derin Öğrenme",
            "Data Science": "Veri Bilimi",
            "Frontend": "Önyüz",
            "Backend": "Arkayüz",
            "Software": "Yazılım",
            "Developer": "Geliştirici",
            "Database": "Veritabanı",
            "Framework": "Çerçeve (Framework)",
            "Template": "Şablon",
            "Matching": "Eşleştirme",
            "Natural Language Processing": "Doğal Dil İşleme",
            "Computer Vision": "Bilgisayarlı Görü",
            "Open Source": "Açık Kaynak",
            "Deployment": "Dağıtım (Deployment)",
        }
        import re
        for eng, tur in translations.items():
            text = re.sub(r'(?i)\b' + re.escape(eng) + r'\b', tur, text)
        return text

    @timed
    def chat(self, user_message: str, *, temperature: float = 0.4, system_prompt: str | None = None) -> str:
        client = self._client_or_none()
        if client is None:
            return user_message

        try:
            resp = client.chat.completions.create(
                model=self.model,
                temperature=temperature,
                messages=[
                    {"role": "system", "content": system_prompt if system_prompt is not None else SYSTEM_PROMPT},
                    {"role": "user", "content": user_message},
                ],
            )
            raw_text = resp.choices[0].message.content or ""
            return self._translate_terms(raw_text)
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
