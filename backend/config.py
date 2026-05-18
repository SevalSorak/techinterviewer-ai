from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    groq_api_key: str | None
    llm_provider: str
    llm_model: str
    avatar_engine: str
    elevenlabs_api_key: str | None
    elevenlabs_voice_id: str | None
    data_csv_path: Path
    assets_dir: Path
    generated_dir: Path
    avatar_base_path: Path


def get_settings() -> Settings:
    assets_dir = BASE_DIR / "assets"
    generated_dir = assets_dir / "generated_videos"
    generated_dir.mkdir(parents=True, exist_ok=True)

    return Settings(
        groq_api_key=os.getenv("GROQ_API_KEY") or None,
        llm_provider=os.getenv("LLM_PROVIDER", "groq"),
        llm_model=os.getenv("LLM_MODEL", "llama-3.3-70b-versatile"),
        avatar_engine=os.getenv("AVATAR_ENGINE", "off"),
        elevenlabs_api_key=os.getenv("ELEVENLABS_API_KEY") or None,
        elevenlabs_voice_id=os.getenv("ELEVENLABS_VOICE_ID") or None,
        data_csv_path=BASE_DIR / "data" / "technical_questions.csv",
        assets_dir=assets_dir,
        generated_dir=generated_dir,
        avatar_base_path=assets_dir / "avatar_base.png",
    )
