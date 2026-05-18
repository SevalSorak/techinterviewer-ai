from __future__ import annotations

import asyncio
import uuid
import wave
from pathlib import Path


# Türkçe ses seçenekleri:
# tr-TR-EmelNeural   → kadın, doğal (önerilen)
# tr-TR-AhmetNeural  → erkek, net
VOICE = "tr-TR-EmelNeural"


class TTSEngine:
    def __init__(self, output_dir: Path, **kwargs):
        self.output_dir = output_dir

    def synthesize(self, text: str) -> Path:
        out_path = self.output_dir / f"{uuid.uuid4().hex}.mp3"
        try:
            import edge_tts
            loop = asyncio.new_event_loop()
            try:
                loop.run_until_complete(
                    self._synthesize(text, str(out_path))
                )
            finally:
                loop.close()
            return out_path
        except Exception as e:
            print(f"Edge TTS hata: {e}")
            return self._silence()

    async def _synthesize(self, text: str, out_path: str) -> None:
        import edge_tts
        communicate = edge_tts.Communicate(text, VOICE)
        await communicate.save(out_path)

    def _silence(self) -> Path:
        out_path = self.output_dir / f"{uuid.uuid4().hex}.wav"
        n = int(0.6 * 22050)
        with wave.open(str(out_path), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(22050)
            wf.writeframes(b"\x00\x00" * n)
        return out_path