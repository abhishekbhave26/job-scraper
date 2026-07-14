from __future__ import annotations

import hashlib

import numpy as np


class SemanticMatcher:
    def __init__(self, db_path: str):
        try: from sentence_transformers import SentenceTransformer
        except ImportError as exc: raise RuntimeError("Install sentence-transformers to enable local semantic matching.") from exc
        self.model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
        self.db_path = db_path

    def score(self, query: str, documents: list[str]) -> list[float]:
        vectors = self.model.encode([query, *documents], normalize_embeddings=True)
        return [float(max(0, min(100, np.dot(vectors[0], item) * 100))) for item in vectors[1:]]

    @staticmethod
    def content_hash(text: str) -> str: return hashlib.sha256(text.encode()).hexdigest()

