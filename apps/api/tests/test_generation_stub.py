from app.schemas.project import Hotspot, ObjectType
from app.services.generation.stub_adapter import StubGenerationAdapter


def test_stub_generation_returns_valid_hotspots_for_three_styles() -> None:
    adapter = StubGenerationAdapter()

    variants = [
        adapter.generate_variant(
            original_key="uploads/room.png",
            style_id=style_id,
            room_type="living_room",
            budget_tier="mid",
        )
        for style_id in ("A", "B", "C")
    ]

    assert [v.style_id for v in variants] == ["A", "B", "C"]

    for variant in variants:
        assert isinstance(variant.preview_image_bytes, bytes)
        assert len(variant.hotspots) >= 2

        # 以既有 Pydantic Hotspot 驗證 bbox 與 object_type 結構合法。
        for hs in variant.hotspots:
            validated = Hotspot(
                bbox=hs.bbox,
                object_type=ObjectType(hs.object_type),
                display_name=hs.display_name,
                product_id=None,
            )
            assert validated.product_id is None
