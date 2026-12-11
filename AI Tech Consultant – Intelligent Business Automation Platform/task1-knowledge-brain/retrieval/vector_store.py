from __future__ import annotations

import hashlib
import math
import os
import re
from typing import Any

import numpy as np

from app.config import settings

EMBEDDING_DIM = 256
_TOKEN_RE = re.compile(r"[a-z0-9]+")


def compute_embedding(text: str) -> list[float]:
    """Generate a deterministic, offline-safe 256-dim semantic + trigram normalized embedding."""
    vec = np.zeros(EMBEDDING_DIM, dtype=np.float32)
    lowered = text.lower()
    tokens = _TOKEN_RE.findall(lowered)

    for tok in tokens:
        h = int(hashlib.md5(tok.encode("utf-8")).hexdigest(), 16)
        idx = h % EMBEDDING_DIM
        sign = 1.0 if ((h >> 8) & 1) == 0 else -1.0
        vec[idx] += sign * 1.5

        # Character trigrams capture morphological similarity (filter/filters/filtering)
        if len(tok) >= 3:
            for i in range(len(tok) - 2):
                tri = tok[i : i + 3]
                th = int(hashlib.md5(tri.encode("utf-8")).hexdigest(), 16)
                t_idx = th % EMBEDDING_DIM
                t_sign = 1.0 if ((th >> 8) & 1) == 0 else -1.0
                vec[t_idx] += t_sign * 0.4

    norm = float(np.linalg.norm(vec))
    if norm > 0:
        vec = vec / norm
    return [round(float(x), 6) for x in vec]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return float(dot / (na * nb))


class VectorStore:
    """ChromaDB vector store wrapper with singleton client and offline-safe fallback."""

    _shared_collection = None
    _shared_ready = False
    _initialized = False

    def __init__(self) -> None:
        if not VectorStore._initialized:
            self._init_chroma()
            VectorStore._initialized = True
        self._collection = VectorStore._shared_collection
        self._ready = VectorStore._shared_ready

    def _init_chroma(self) -> None:
        try:
            import chromadb
            from chromadb.config import Settings as ChromaSettings

            chroma_settings = ChromaSettings(anonymized_telemetry=False)
            chroma_host = os.getenv("CHROMA_HOST", "").strip()
            chroma_port = int(os.getenv("CHROMA_PORT", "8000"))
            if chroma_host:
                client = chromadb.HttpClient(host=chroma_host, port=chroma_port, settings=chroma_settings)
            else:
                os.makedirs(settings.chroma_persist_dir, exist_ok=True)
                client = chromadb.PersistentClient(path=settings.chroma_persist_dir, settings=chroma_settings)

            VectorStore._shared_collection = client.get_or_create_collection(
                name="knowledge_brain_chunks",
                metadata={"hnsw:space": "cosine"},
            )
            VectorStore._shared_ready = True
        except Exception:
            VectorStore._shared_collection = None
            VectorStore._shared_ready = False

    @property
    def is_ready(self) -> bool:
        return self._ready

    def upsert_chunk(
        self,
        *,
        chunk_uid: str,
        content: str,
        embedding: list[float],
        metadata: dict[str, Any],
    ) -> None:
        if not self._collection:
            return
        try:
            clean_meta = {
                k: (v if isinstance(v, (str, int, float, bool)) else str(v))
                for k, v in metadata.items()
            }
            self._collection.upsert(
                ids=[chunk_uid],
                embeddings=[embedding],
                documents=[content],
                metadatas=[clean_meta],
            )
        except Exception:
            pass

    def delete_chunk(self, chunk_uid: str) -> None:
        if not self._collection:
            return
        try:
            self._collection.delete(ids=[chunk_uid])
        except Exception:
            pass

    def query(self, query_embedding: list[float], top_k: int = 10) -> list[dict[str, Any]]:
        if not self._collection:
            return []
        try:
            count = self._collection.count()
            if count == 0:
                return []
            n = min(top_k, count)
            res = self._collection.query(query_embeddings=[query_embedding], n_results=n)
            ids = (res.get("ids") or [[]])[0]
            distances = (res.get("distances") or [[]])[0]
            out: list[dict[str, Any]] = []
            for uid, dist in zip(ids, distances):
                # Convert cosine distance to similarity [0..1]
                sim = max(0.0, min(1.0, 1.0 - float(dist)))
                out.append({"chunk_uid": uid, "semantic_score": sim})
            return out
        except Exception:
            return []
