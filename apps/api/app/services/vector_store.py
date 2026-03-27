"""向量儲存與查詢（Chroma + InMemory）。"""

from __future__ import annotations

import math
import os
from dataclasses import dataclass

import chromadb


@dataclass
class VectorDocument:
    product_id: str
    embedding: list[float]
    category: str
    style_tags: list[str]


class InMemoryVectorStore:
    """測試用向量儲存。"""

    def __init__(self) -> None:
        self._docs: list[VectorDocument] = []

    def upsert(self, docs: list[VectorDocument]) -> None:
        existing = {doc.product_id: doc for doc in self._docs}
        for doc in docs:
            existing[doc.product_id] = doc
        self._docs = list(existing.values())

    def query(self, *, embedding: list[float], category: str, style_id: str, top_k: int = 1) -> list[str]:
        filtered = [
            doc
            for doc in self._docs
            if doc.category == category and style_id in doc.style_tags
        ]
        ranked = sorted(filtered, key=lambda d: _cosine_distance(embedding, d.embedding))
        return [doc.product_id for doc in ranked[:top_k]]


class ChromaVectorStore:
    """正式環境向量儲存（Chroma HTTP）。"""

    def __init__(self, *, url: str | None = None, collection_name: str | None = None) -> None:
        target_url = url or os.getenv("CHROMA_URL", "http://localhost:8001")
        target_collection = collection_name or os.getenv("CHROMA_COLLECTION_PRODUCTS", "products")

        host, port = _parse_host_port(target_url)
        client = chromadb.HttpClient(host=host, port=port)
        self._collection = client.get_or_create_collection(name=target_collection)

    def upsert(self, docs: list[VectorDocument]) -> None:
        if not docs:
            return

        ids = [doc.product_id for doc in docs]
        embeddings = [doc.embedding for doc in docs]
        metadatas = [
            {
                "product_id": doc.product_id,
                "category": doc.category,
                "style_tags": ",".join(doc.style_tags),
            }
            for doc in docs
        ]
        self._collection.upsert(ids=ids, embeddings=embeddings, metadatas=metadatas)

    def query(self, *, embedding: list[float], category: str, style_id: str, top_k: int = 1) -> list[str]:
        result = self._collection.query(query_embeddings=[embedding], n_results=max(top_k * 5, 10))

        ids = result.get("ids", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]

        matched: list[str] = []
        for pid, meta in zip(ids, metadatas):
            if not meta:
                continue
            if meta.get("category") != category:
                continue
            tags = str(meta.get("style_tags", ""))
            tag_set = {t.strip() for t in tags.split(",") if t.strip()}
            if style_id in tag_set:
                matched.append(pid)
            if len(matched) >= top_k:
                break

        return matched


def _cosine_distance(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0 or norm_b == 0:
        return 1.0
    similarity = dot / (norm_a * norm_b)
    return 1.0 - similarity


def _parse_host_port(url: str) -> tuple[str, int]:
    stripped = url.replace("http://", "").replace("https://", "")
    host, port = stripped.split(":", 1)
    return host, int(port)
