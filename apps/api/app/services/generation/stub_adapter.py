"""GenerationAdapter stub 實作。"""

from __future__ import annotations

from app.schemas.project import ObjectType

from .base import GeneratedHotspot, GeneratedVariant, GenerationAdapter


class StubGenerationAdapter(GenerationAdapter):
    """回傳固定預覽與固定熱區，供整合測試使用。"""

    _PNG_1X1 = (
        b"\x89PNG\r\n\x1a\n"
        b"\x00\x00\x00\rIHDR"
        b"\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00"
        b"\x90wS\xde"
        b"\x00\x00\x00\x0bIDATx\x9cc``\x00\x00\x00\x03\x00\x01"
        b"+\tM\x84"
        b"\x00\x00\x00\x00IEND\xaeB`\x82"
    )

    def generate_variant(
        self,
        *,
        original_key: str,
        style_id: str,
        room_type: str,
        budget_tier: str,
    ) -> GeneratedVariant:
        _ = (original_key, room_type, budget_tier)

        hotspots = [
            GeneratedHotspot(
                bbox=(0.08, 0.48, 0.52, 0.90),
                object_type=ObjectType.SOFA,
                display_name="雙人沙發",
            ),
            GeneratedHotspot(
                bbox=(0.55, 0.12, 0.86, 0.44),
                object_type=ObjectType.ART,
                display_name="牆面裝飾畫",
            ),
            GeneratedHotspot(
                bbox=(0.60, 0.52, 0.82, 0.88),
                object_type=ObjectType.PLANT,
                display_name="植栽",
            ),
        ]

        return GeneratedVariant(
            style_id=style_id,
            preview_image_bytes=self._PNG_1X1,
            hotspots=hotspots,
        )
