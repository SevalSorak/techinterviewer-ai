from __future__ import annotations

import json
import re
import shutil
import tempfile
import threading
import uuid
from pathlib import Path
from typing import Dict, Any, Optional

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .avatar_engine import AvatarEngine
from .config import BASE_DIR, get_settings
from .evaluator import Evaluator
from .llm_engine import LLMEngine
from .question_loader import QuestionLoader
from .session_manager import SessionManager
from .stt_engine import STTEngine
from .tts_engine import TTSEngine


settings = get_settings()

question_loader = QuestionLoader(str(settings.data_csv_path))
llm = LLMEngine(api_key=settings.groq_api_key, model=settings.llm_model)
evaluator = Evaluator(llm)
tts = TTSEngine(output_dir=settings.generated_dir)
avatar = AvatarEngine()
stt = STTEngine(model_size="medium")
sessions = SessionManager()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/assets", StaticFiles(directory=str(settings.assets_dir)), name="assets")
app.mount("/frontend", StaticFiles(directory=str(BASE_DIR / "frontend")), name="frontend")

_jobs: Dict[str, Dict[str, Any]] = {}
_prefetch: Dict[str, Dict[str, Any]] = {}


# ── Pydantic modelleri ──
class StartBody(BaseModel):
    role: str
    difficulty: str
    question_count: int

class MessageBody(BaseModel):
    session_id: str
    message: str
    use_avatar: bool = True


# ════════════════════════════════
#  CACHE YARDIMCILARI
# ════════════════════════════════

def _safe_dirname(s: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_\-]", "_", s).strip("_").lower()

def _load_cache_index() -> dict:
    index_path = settings.assets_dir / "generated_videos" / "cache" / "index.json"
    if index_path.exists():
        try:
            return json.loads(index_path.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}

def _get_cached_video(role: str, difficulty: str, question_id: int) -> Optional[dict]:
    import time
    t0 = time.perf_counter()
    index = _load_cache_index()
    slot_key = f"{_safe_dirname(role)}__{_safe_dirname(difficulty)}"
    entry = index.get(slot_key, {}).get(str(question_id))
    if entry:
        rel = entry["video_url"].replace("/assets/", "")
        actual_path = settings.assets_dir / rel
        if actual_path.exists():
            print(f"[timing] cache hit: {(time.perf_counter()-t0)*1000:.1f}ms")
            return {"text": entry["text"], "video_url": entry["video_url"]}
    print(f"[timing] cache miss: {(time.perf_counter()-t0)*1000:.1f}ms")
    return None

def _make_media_url(video_path, wav_path):
    if video_path:
        return f"/assets/generated_videos/{video_path.name}"
    return f"/assets/generated_videos/{wav_path.name}"

def _produce_question_media(q) -> dict:
    cached = _get_cached_video(q.role, q.difficulty, q.id)
    if cached:
        print(f"[cache] ⚡ Hit! soru {q.id}")
        return cached

    print(f"[cache] Miss, üretiliyor: soru {q.id}")
    ask_prompt = (
        "Bir teknik mülakat sorusunu adaya sıcak bir şekilde sor. "
        "Sadece soruyu yaz, değerlendirme yapma.\n"
        f"Soru: {q.question}"
    )
    text = llm.chat(ask_prompt)
    if not text.strip():
        text = q.question
    wav_path = tts.synthesize(text)
    video_path = avatar.generate(
        wav_path=wav_path, image_path=settings.avatar_base_path
    )
    return {"text": text, "video_url": _make_media_url(video_path, wav_path)}


# ════════════════════════════════
#  ARKA PLAN İŞLERİ
# ════════════════════════════════

def _build_start_job(session_id: str, role: str, difficulty: str):
    try:
        greet_prompt = (
            f"Bir teknik mülakatı başlatıyoruz. Rol: {role}. Zorluk: {difficulty}. "
            "Adayı 1-2 cümleyle karşıla ve hazır olup olmadığını sor."
        )
        text = llm.chat(greet_prompt)
        if not text.strip():
            text = "Merhaba, ben Aylin. Hazırsan ilk soruyla başlayalım."
        wav_path = tts.synthesize(text)
        _jobs[session_id] = {
            "status": "done",
            "data": {"text": text, "video_url": _make_media_url(None, wav_path)},
        }
    except Exception as e:
        _jobs[session_id] = {"status": "error", "error": str(e)}


def _build_message_job(job_key: str, session_id: str, message: str):
    try:
        session = sessions.get(session_id)
        if session is None:
            _jobs[job_key] = {"status": "error", "error": "Session not found"}
            return

        # ── Selamlama fazı ──
        if not session.greeted:
            session.greeted = True
            q = sessions.current_question(session_id)
            if q is None:
                _jobs[job_key] = {"status": "done", "data": {
                    "type": "report", "text": "Mülakat tamamlandı.",
                    "video_url": None, "report": sessions.report(session_id),
                }}
                return
            media = _produce_question_media(q)
            _jobs[job_key] = {"status": "done", "data": {"type": "question", **media}}
            _start_prefetch(session_id)
            return

        # ── Normal akış ──
        q = sessions.current_question(session_id)
        if q is None:
            _jobs[job_key] = {"status": "done", "data": {
                "type": "report", "text": "Mülakat tamamlandı. Raporunu hazırladım.",
                "video_url": None, "report": sessions.report(session_id),
            }}
            return

        # Intent kontrolü
        intent_raw = llm.chat(
            f"Soru: '{q.question}'\nKullanıcı: '{message}'\n"
            "Bu mesaj mülakat sorusuna verilmiş bir yanıt mı (bilmiyorum, fikrim yok, pas vb. sözcükler de yanıttır) "
            "yoksa sistemle ilgili teknik bir sorun/şikayet mi (örn: 'sesin gelmiyor', 'tekrarla', 'anlamadım')?\n"
            "Yanıt ise sadece 'cevap', sorun/şikayet ise sadece 'sorun' yaz.",
            temperature=0.1,
            system_prompt="Sen sadece 'cevap' veya 'sorun' yazan bir sınıflandırıcısın. Ek hiçbir açıklama yapma."
        ).strip().lower()
        is_answer = "cevap" in intent_raw or "sorun" not in intent_raw

        if not is_answer:
            text = llm.chat(
                f"Mülakat katılımcısı mülakat dışı bir şey söyledi: '{message}'. "
                f"Buna çok kısa yanıt ver ve mevcut soruya geri dön: {q.question}"
            )
            if not text.strip():
                text = f"Özür dilerim, soruya dönelim: {q.question}"
            wav_path = tts.synthesize(text)
            _jobs[job_key] = {"status": "done", "data": {
                "type": "question", "text": text,
                "video_url": _make_media_url(None, wav_path),
            }}
            return

        ev = evaluator.evaluate(question=q.question, expected_answer=q.answer, user_answer=message)
        sessions.add_evaluation(session_id, question=q, user_answer=message, evaluation=ev)

        if sessions.is_finished(session_id):
            report = sessions.report(session_id)
            text = llm.chat(
                "Mülakat bitti. Adaya 2-3 cümleyle kapanış yap, güçlü yönlerini ve "
                "geliştirmesi gerekenleri kısaca söyle."
            )
            if not text.strip():
                text = "Teşekkürler! Genel olarak iyi ilerledin."
            wav_path = tts.synthesize(text)
            _jobs[job_key] = {"status": "done", "data": {
                "type": "report", "text": text,
                "video_url": _make_media_url(None, wav_path), "report": report,
            }}
            return

        # Sonraki soru — önce runtime prefetch'e bak, sonra cache
        next_q = sessions.current_question(session_id)
        assert next_q is not None

        pf = _prefetch.get(session_id)
        if pf and pf.get("status") == "done" and pf.get("question_id") == next_q.id:
            print(f"[prefetch] ⚡ Runtime hit! soru {next_q.id}")
            media = {"text": pf["text"], "video_url": pf["video_url"]}
            _prefetch.pop(session_id, None)
        else:
            media = _produce_question_media(next_q)

        _jobs[job_key] = {"status": "done", "data": {"type": "question", **media}}
        _start_prefetch(session_id)

    except Exception as e:
        _jobs[job_key] = {"status": "error", "error": str(e)}


def _prefetch_worker(session_id: str):
    try:
        next_q = sessions.current_question(session_id)
        if next_q is None:
            return
        if _get_cached_video(next_q.role, next_q.difficulty, next_q.id):
            return  # Cache'de var, prefetch gerekmez
        text = llm.chat(
            "Bir teknik mülakat sorusunu adaya sıcak bir şekilde sor. Sadece soruyu yaz.\n"
            f"Soru: {next_q.question}"
        )
        if not text.strip():
            text = next_q.question
        wav_path = tts.synthesize(text)
        video_path = avatar.generate(
            wav_path=wav_path, image_path=settings.avatar_base_path
        )
        _prefetch[session_id] = {
            "status": "done", "text": text,
            "video_url": _make_media_url(video_path, wav_path),
            "question_id": next_q.id,
        }
        print(f"[prefetch] ✅ Hazır: soru {next_q.id}")
    except Exception as e:
        print(f"[prefetch] ❌ Hata: {e}")


def _start_prefetch(session_id: str):
    threading.Thread(target=_prefetch_worker, args=(session_id,), daemon=True).start()


# ════════════════════════════════
#  ENDPOINTS
# ════════════════════════════════

@app.get("/")
def root():
    return FileResponse(str(BASE_DIR / "frontend" / "index.html"))

@app.get("/api/roles")
def get_roles():
    return {
        "roles": question_loader.get_roles(),
        "difficulties": question_loader.get_difficulties(),
        "breakdown": question_loader.get_breakdown(),
        "total_questions": len(question_loader._load())
    }

@app.get("/api/cache/status")
def cache_status():
    index = _load_cache_index()
    total = sum(len(v) for v in index.values())
    return {"cached_videos": total, "slots": list(index.keys())}

@app.post("/api/start")
def start_interview(body: StartBody):
    questions = question_loader.sample_questions(body.role, body.difficulty, body.question_count, seed=None)
    if not questions:
        raise HTTPException(status_code=400, detail="Seçilen filtrelerle soru bulunamadı")
    session = sessions.create(role=body.role, difficulty=body.difficulty, questions=questions)
    session_id = session.session_id
    _jobs[session_id] = {"status": "pending"}
    threading.Thread(target=_build_start_job, args=(session_id, body.role, body.difficulty), daemon=True).start()
    return {"session_id": session_id, "total_questions": len(questions)}

@app.get("/api/status/{session_id}")
def get_status(session_id: str):
    job = _jobs.get(session_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job

@app.post("/api/message")
def post_message(body: MessageBody):
    if sessions.get(body.session_id) is None:
        raise HTTPException(status_code=404, detail="Session not found")
    job_key = f"{body.session_id}_{uuid.uuid4().hex[:8]}"
    _jobs[job_key] = {"status": "pending"}
    threading.Thread(target=_build_message_job, args=(job_key, body.session_id, body.message), daemon=True).start()
    return {"job_key": job_key}

@app.get("/api/job/{job_key}")
def get_job(job_key: str):
    job = _jobs.get(job_key)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job

@app.get("/api/report/{session_id}")
def get_report(session_id: str):
    return sessions.report(session_id)

import io
from .pdf_report_endpoint import PDFReport

@app.get("/api/report/{session_id}/pdf")
def get_report_pdf(session_id: str):
    report = sessions.report(session_id)

    try:
        import reportlab  # noqa: F401
    except ImportError:
        raise HTTPException(
            status_code=500,
            detail="reportlab kurulu degil. Calistir: pip install reportlab"
        )

    buf = io.BytesIO()
    PDFReport(buf, report, session_id).build()
    pdf_bytes = buf.getvalue()
    buf.close()

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="techinterview_report_{session_id[:8]}.pdf"'
        },
    )

@app.get("/api/metrics")
def get_metrics():
    return {
        "active_sessions": sessions.get_active_sessions_count(),
        "total_questions": len(question_loader._load()),
        "supported_roles": len(question_loader.get_roles()),
        "supported_inputs": ["audio", "text"],
        "real_time_eval": True,
        "llm_analysis_enabled": llm._client_or_none() is not None
    }

@app.post("/api/transcribe")
async def transcribe_audio(file: UploadFile = File(...)):
    suffix = Path(file.filename).suffix or ".webm"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = Path(tmp.name)
    try:
        text = stt.transcribe_file(tmp_path)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        tmp_path.unlink(missing_ok=True)
    return {"text": text}