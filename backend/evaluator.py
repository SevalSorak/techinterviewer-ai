from __future__ import annotations

from dataclasses import dataclass

from .llm_engine import LLMEngine


@dataclass(frozen=True)
class Evaluation:
    score: int
    feedback: str
    missed_points: list[str]
    strong_points: list[str]
    eval_ms: float = 0.0


class Evaluator:
    def __init__(self, llm: LLMEngine):
        self.llm = llm

    def evaluate(self, *, question: str, expected_answer: str, user_answer: str) -> Evaluation:
        prompt = (
            "Aşağıdaki teknik mülakat cevabını 0-10 arasında değerlendir ve SADECE JSON döndür.\n"
            "JSON formatı tam olarak şu olmalı:\n"
            "{\n"
            "  \"score\": <0-10>,\n"
            "  \"feedback\": \"<Türkçe, 2-3 cümle>\",\n"
            "  \"missed_points\": [\"...\"],\n"
            "  \"strong_points\": [\"...\"]\n"
            "}\n\n"
            f"Soru: {question}\n"
            f"Beklenen Cevap (referans): {expected_answer}\n"
            f"Adayın Cevabı: {user_answer}\n"
        )

        import time
        t0 = time.perf_counter()
        data = self.llm.chat_json(prompt, temperature=0.2)
        eval_ms = (time.perf_counter() - t0) * 1000

        score = data.get("score")
        try:
            score_int = int(score)
        except Exception:
            score_int = 0
        score_int = max(0, min(10, score_int))

        feedback = str(data.get("feedback") or "")
        missed_points = data.get("missed_points")
        if not isinstance(missed_points, list):
            missed_points = []
        missed_points = [str(x) for x in missed_points if str(x).strip()]

        strong_points = data.get("strong_points")
        if not isinstance(strong_points, list):
            strong_points = []
        strong_points = [str(x) for x in strong_points if str(x).strip()]

        if not feedback:
            feedback = "Cevabını daha net ve örneklerle desteklersen daha iyi olur."

        return Evaluation(
            score=score_int,
            feedback=feedback,
            missed_points=missed_points,
            strong_points=strong_points,
            eval_ms=eval_ms,
        )
