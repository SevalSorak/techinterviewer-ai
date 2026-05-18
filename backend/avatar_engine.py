from __future__ import annotations
import uuid, requests
from pathlib import Path

COLAB_URL = "https://transform-collision-hatchery.ngrok-free.dev"  # Colab'dan kopyaladığın URL

class AvatarEngine:
    def __init__(self, **kwargs):
        pass

    def generate(self, *, wav_path: Path, image_path: Path, use_avatar: bool) -> Path | None:
        if not use_avatar:
            return None
        if not image_path.exists():
            print(f"Avatar görseli bulunamadı: {image_path}")
            return None

        try:
            with open(image_path, "rb") as img, open(wav_path, "rb") as audio:
                response = requests.post(
                    f"{COLAB_URL}/generate",
                    files={
                        "image": ("avatar.png", img, "image/png"),
                        "audio": ("audio.wav", audio, "audio/wav"),
                    },
                    timeout=300  # LivePortrait yavaş olabilir
                )

            if response.status_code != 200:
                print(f"Colab API hata: {response.status_code}")
                return None

            # Gelen videoyu kaydet
            out_path = wav_path.parent / f"{uuid.uuid4().hex}_avatar.mp4"
            out_path.write_bytes(response.content)
            return out_path

        except Exception as e:
            print(f"Colab bağlantı hatası: {e}")
            return None