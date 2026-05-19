from __future__ import annotations

import time
import uuid
from dataclasses import asdict, dataclass

from .evaluator import Evaluation
from .question_loader import Question
from .metrics_utils import timed


@dataclass
class SessionState:
    session_id: str
    role: str
    difficulty: str
    questions: list[Question]
    current_index: int
    evaluations: list[dict]
    created_at: float
    greeted: bool = False


class SessionManager:
    def __init__(self):
        self._sessions: dict[str, SessionState] = {}

    def get_active_sessions_count(self) -> int:
        return len(self._sessions)

    def create(self, *, role: str, difficulty: str, questions: list[Question]) -> SessionState:
        sid = uuid.uuid4().hex
        state = SessionState(
            session_id=sid,
            role=role,
            difficulty=difficulty,
            questions=questions,
            current_index=0,
            evaluations=[],
            created_at=time.time(),
        )
        self._sessions[sid] = state
        return state

    def get(self, session_id: str) -> SessionState | None:
        return self._sessions.get(session_id)

    def current_question(self, session_id: str) -> Question | None:
        s = self.get(session_id)
        if s is None:
            return None
        if s.current_index >= len(s.questions):
            return None
        return s.questions[s.current_index]

    def add_evaluation(self, session_id: str, *, question: Question, user_answer: str, evaluation: Evaluation) -> None:
        s = self.get(session_id)
        if s is None:
            return
        s.evaluations.append(
            {
                "question_id": question.id,
                "question": question.question,
                "expected_answer": question.answer,
                "user_answer": user_answer,
                **asdict(evaluation),
            }
        )
        s.current_index += 1

    def is_finished(self, session_id: str) -> bool:
        s = self.get(session_id)
        if s is None:
            return True
        return s.current_index >= len(s.questions)

    @timed
    def report(self, session_id: str) -> dict:
        s = self.get(session_id)
        if s is None:
            return {"average_score": 0, "grade": "F", "evaluations": []}

        scores = [int(e.get("score", 0)) for e in s.evaluations]
        avg = (sum(scores) / len(scores)) if scores else 0.0

        if avg >= 8.0:
            grade = "A"
        elif avg >= 6.5:
            grade = "B"
        elif avg >= 5.0:
            grade = "C"
        elif avg >= 3.5:
            grade = "D"
        else:
            grade = "F"

        duration_sec = time.time() - s.created_at

        return {
            "average_score": round(avg, 2),
            "grade": grade,
            "duration_seconds": round(duration_sec, 2),
            "evaluations": s.evaluations,
        }
