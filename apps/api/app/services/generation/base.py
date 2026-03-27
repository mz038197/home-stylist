"""GenerationAdapter 抽象介面與資料型別。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.schemas.project import ObjectType


@dataclass
class GeneratedHotspot:
    """生成管線輸出的原始熱區（不含 product_id）。"""

    bbox: tuple[float, float, float, float]
    object_type: ObjectType
    display_name: str


@dataclass
class GeneratedVariant:
    """單一 style 生成結果。"""

    style_id: str
    preview_image_bytes: bytes
    hotspots: list[GeneratedHotspot]


class GenerationAdapter(ABC):
    """生成適配器抽象介面。"""

    @abstractmethod
    def generate_variant(
        self,
        *,
        original_key: str,
        style_id: str,
        room_type: str,
        budget_tier: str,
    ) -> GeneratedVariant:
        raise NotImplementedError
