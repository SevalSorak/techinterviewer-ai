from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Question:
    id: int
    role: str
    subcategory: str
    difficulty: str
    question: str
    answer: str


class QuestionLoader:
    def __init__(self, csv_path: str):
        self.csv_path = csv_path
        self._df: pd.DataFrame | None = None

    def _load(self) -> pd.DataFrame:
        if self._df is None:
            df = pd.read_csv(self.csv_path)
            expected = {"id", "role", "subcategory", "difficulty", "question", "answer"}
            missing = expected.difference(set(df.columns))
            if missing:
                raise ValueError(f"CSV missing columns: {sorted(missing)}")
            self._df = df
        return self._df

    def get_roles(self) -> list[str]:
        df = self._load()
        roles = sorted({str(x).strip() for x in df["role"].dropna().tolist() if str(x).strip()})
        return roles

    def get_difficulties(self) -> list[str]:
        df = self._load()
        diffs = sorted({str(x).strip() for x in df["difficulty"].dropna().tolist() if str(x).strip()})
        return diffs

    def get_breakdown(self) -> list[dict]:
        df = self._load()
        breakdown = df.groupby(["role", "difficulty"]).size().to_dict()
        return [{"role": str(k[0]), "difficulty": str(k[1]), "count": int(v)} for k, v in breakdown.items()]

    def sample_questions(self, role: str, difficulty: str, count: int, seed: int | None = None) -> list[Question]:
        df = self._load()
        f = df
        if role:
            f = f[f["role"].astype(str) == role]
        if difficulty:
            f = f[f["difficulty"].astype(str) == difficulty]
        if len(f) == 0:
            return []

        n = max(1, int(count))
        n = min(n, len(f))
        sampled = f.sample(n=n, random_state=seed)
        out: list[Question] = []
        for _, row in sampled.iterrows():
            out.append(
                Question(
                    id=int(row["id"]),
                    role=str(row["role"]),
                    subcategory=str(row["subcategory"]),
                    difficulty=str(row["difficulty"]),
                    question=str(row["question"]),
                    answer=str(row["answer"]),
                )
            )
        return out
