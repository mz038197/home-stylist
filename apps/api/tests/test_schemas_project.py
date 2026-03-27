import pytest
from pydantic import ValidationError

from app.schemas.project import Hotspot, ProjectResult, ProjectStatus, StyleVariant, StyleVariantId


def test_hotspot_bbox_normalized() -> None:
    hotspot = Hotspot(
        bbox=(0.1, 0.2, 0.5, 0.6),
        object_type="sofa",
        display_name="沙發",
        product_id="p1",
    )

    assert hotspot.bbox == (0.1, 0.2, 0.5, 0.6)


def test_hotspot_rejects_bbox_out_of_range() -> None:
    with pytest.raises(ValidationError):
        Hotspot(
            bbox=(0.0, 0.0, 1.1, 0.5),
            object_type="sofa",
            display_name="x",
            product_id=None,
        )


def test_project_result_accepts_variants() -> None:
    result = ProjectResult(
        project_id="proj_001",
        status=ProjectStatus.READY,
        variants=[
            StyleVariant(
                style_id=StyleVariantId.A,
                preview_image_url="https://example.com/a.jpg",
                hotspots=[],
            )
        ],
    )

    assert result.status == ProjectStatus.READY
    assert len(result.variants) == 1
