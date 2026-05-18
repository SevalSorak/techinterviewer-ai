"""
build_cache.py — Belirtilen zorluk seviyesi için video önbelleği oluşturur.

Kullanım:
    python -m backend.build_cache

Ne yapar:
    - Her rol için sabit 5 soruyu seçer (seed=42)
    - LLM ile Aylin'in ağzından soruyu yeniden yazar
    - TTS ile sese çevirir
    - Avatar videosu üretir
    - assets/generated_videos/cache/<rol>/easy/<soru_id>.mp4 olarak kaydeder
    - assets/generated_videos/cache/index.json günceller

Resume destekli: yarıda kalırsa kaldığı yerden devam eder.
"""
from __future__ import annotations

import json
import re
import shutil
import time
from pathlib import Path

from .avatar_engine import AvatarEngine
from .config import BASE_DIR, get_settings
from .llm_engine import LLMEngine
from .question_loader import QuestionLoader
from .tts_engine import TTSEngine

# ── Ayarlar ──────────────────────────────────────────────
DIFFICULTY     = "easy"   # Sadece easy
QUESTIONS_PER  = 5        # Her rolden kaç soru
CACHE_SEED     = 42       # Sabit soru seçimi
# ─────────────────────────────────────────────────────────


def safe_dirname(s: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_\-]", "_", s).strip("_").lower()


def build_cache():
    settings   = get_settings()
    loader     = QuestionLoader(str(settings.data_csv_path))
    llm        = LLMEngine(api_key=settings.groq_api_key, model=settings.llm_model)
    tts        = TTSEngine(output_dir=settings.generated_dir)
    avatar     = AvatarEngine()
    use_avatar = settings.avatar_engine == "liveportrait"

    cache_dir  = settings.assets_dir / "generated_videos" / "cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    index_path = cache_dir / "index.json"

    # Varolan index'i yükle (resume)
    index: dict = {}
    if index_path.exists():
        try:
            index = json.loads(index_path.read_text(encoding="utf-8"))
        except Exception:
            index = {}

    roles = loader.get_roles()
    total = len(roles) * QUESTIONS_PER
    done = skipped = errors = 0

    print(f"\n{'='*60}")
    print(f"Cache builder — zorluk: {DIFFICULTY.upper()}")
    print(f"Roller ({len(roles)}): {roles}")
    print(f"Toplam video: {total}")
    print(f"{'='*60}\n")

    for role in roles:
        questions = loader.sample_questions(role, DIFFICULTY, QUESTIONS_PER, seed=CACHE_SEED)
        if not questions:
            print(f"⚠️  [{role}] Soru bulunamadı, atlanıyor.")
            continue

        slot_key = f"{safe_dirname(role)}__{safe_dirname(DIFFICULTY)}"
        slot_dir = cache_dir / safe_dirname(role) / safe_dirname(DIFFICULTY)
        slot_dir.mkdir(parents=True, exist_ok=True)

        if slot_key not in index:
            index[slot_key] = {}

        for i, q in enumerate(questions):
            q_key     = str(q.id)
            video_file = slot_dir / f"{q.id}.mp4"
            wav_file   = slot_dir / f"{q.id}.wav"

            if q_key in index[slot_key] and video_file.exists():
                print(f"  ✅ [{role}] Soru {q.id} zaten var, atlanıyor.")
                skipped += 1
                done    += 1
                continue

            print(f"\n  🎬 [{role}] Soru {i+1}/{len(questions)} (id={q.id})")
            print(f"     {q.question[:70]}...")

            try:
                # 1. LLM
                text = llm.chat(
                    "Bir teknik mülakat sorusunu adaya sıcak bir şekilde sor. "
                    "Sadece soruyu yaz, değerlendirme yapma.\n"
                    f"Soru: {q.question}"
                )
                if not text.strip():
                    text = q.question
                print(f"     LLM ✓  {text[:60]}...")

                # 2. TTS
                tmp_wav = tts.synthesize(text)
                shutil.copy2(tmp_wav, wav_file)
                print(f"     TTS ✓  {wav_file.name}")

                # 3. Avatar
                video_path = avatar.generate(
                    wav_path=wav_file,
                    image_path=settings.avatar_base_path,
                    use_avatar=use_avatar,
                )

                if video_path and video_path.exists():
                    shutil.copy2(video_path, video_file)
                    media_url = (
                        f"/assets/generated_videos/cache/"
                        f"{safe_dirname(role)}/{safe_dirname(DIFFICULTY)}/{q.id}.mp4"
                    )
                    print(f"     Avatar ✓  {video_file.name}")
                else:
                    media_url = (
                        f"/assets/generated_videos/cache/"
                        f"{safe_dirname(role)}/{safe_dirname(DIFFICULTY)}/{q.id}.wav"
                    )
                    print(f"     Avatar ✗  ses kullanılacak")

                # Index güncelle
                index[slot_key][q_key] = {
                    "question_id": q.id,
                    "question":    q.question,
                    "text":        text,
                    "video_url":   media_url,
                }
                index_path.write_text(
                    json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8"
                )

                done += 1
                print(f"     ✅ {done}/{total} tamamlandı")
                time.sleep(0.3)

            except Exception as e:
                errors += 1
                print(f"     ❌ HATA: {e}")

    print(f"\n{'='*60}")
    print(f"Bitti!  Yeni: {done - skipped}  |  Atlandı: {skipped}  |  Hata: {errors}")
    print(f"Index: {index_path}")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    build_cache()