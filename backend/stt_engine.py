from __future__ import annotations
from pathlib import Path

import soundfile as sf
import whisper


class STTEngine:
    def __init__(self, model_size: str = "medium"):
        print(f"Whisper yükleniyor: {model_size} ...")
        self.model = whisper.load_model(model_size)
        print("Whisper hazır.")

    def transcribe_file(self, audio_path: Path) -> str:
        suffix = audio_path.suffix.lower()
        try:
            if suffix == ".wav":
                audio, sr = sf.read(str(audio_path), dtype="float32", always_2d=False)
                if sr != 16000:
                    raise RuntimeError("WAV örnekleme hızı 16000 Hz olmalı (ffmpeg yokken dönüştürülemiyor).")
                result = self.model.transcribe(audio, language="tr")
            else:
                result = self.model.transcribe(str(audio_path), language="tr")
            return str(result.get("text", "")).strip()
        except FileNotFoundError as e:
            raise RuntimeError(
                "Whisper ses dosyasını okumak için ffmpeg çağırıyor ama sistemde ffmpeg bulunamadı. "
                "Çözüm: Windows'a ffmpeg kur ve PATH'e ekle; veya yalnızca 16000 Hz mono .wav yükle."
            ) from e