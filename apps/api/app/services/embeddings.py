"""Embedding 適配器（MVP stub）。"""

from __future__ import annotations

import hashlib
import random


class StubImageEmbedder:
    """以固定 seed 產生可重現向量，模擬 embed_image(bytes)。"""

    def __init__(self, dimension: int = 8) -> None:
        self.dimension = dimension

    def embed_image(self, content: bytes) -> list[float]:
        digest = hashlib.sha256(content).hexdigest()
        seed = int(digest[:16], 16)
        rng = random.Random(seed)
        return [rng.uniform(-1.0, 1.0) for _ in range(self.dimension)]
