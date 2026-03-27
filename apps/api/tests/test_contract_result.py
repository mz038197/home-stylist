import json
from pathlib import Path


FIXTURE_PATH = Path(__file__).parent / "fixtures" / "sample_result.json"


def test_sample_result_contract_shape() -> None:
    payload = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))

    assert set(payload.keys()) == {
        "project_id",
        "status",
        "primary_style_tag",
        "variants",
        "error_code",
    }

    assert payload["status"] in {"queued", "generating", "ready", "failed"}
    assert isinstance(payload["variants"], list)

    if payload["variants"]:
        variant = payload["variants"][0]
        assert set(variant.keys()) == {"style_id", "preview_image_url", "hotspots"}
        assert isinstance(variant["hotspots"], list)

        if variant["hotspots"]:
            hotspot = variant["hotspots"][0]
            assert set(hotspot.keys()) == {"bbox", "object_type", "display_name", "product_id"}
            assert len(hotspot["bbox"]) == 4
