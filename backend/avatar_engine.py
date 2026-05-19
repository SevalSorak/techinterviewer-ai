from __future__ import annotations
from pathlib import Path


class AvatarEngine:
    """
    LivePortrait kaldırıldı.
    Tüm avatar animasyonu artık frontend'de sprite tabanlı yapılıyor
    (index.html → startMouthAnimation).
    Bu sınıf geriye dönük uyumluluk için kalıyor; generate() her zaman None döner.
    """

    def __init__(self, **kwargs):
        pass

    def generate(self, *, wav_path: Path, image_path: Path, use_avatar: bool = True) -> Path | None:
        return None