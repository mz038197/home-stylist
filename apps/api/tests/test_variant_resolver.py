from pathlib import Path

import pytest

from app.services.variant_resolver import VariantResolutionError, VariantResolver


def _variants_path() -> Path:
    return Path(__file__).resolve().parents[3] / "config" / "style_variants.yaml"


def test_resolve_returns_three_distinct_styles() -> None:
    resolver = VariantResolver(_variants_path())

    result = resolver.resolve("地中海")

    assert result == ("地中海", "現代簡約", "侘寂")
    assert len(set(result)) == 3


def test_resolve_raises_when_primary_not_configured() -> None:
    resolver = VariantResolver(_variants_path())

    with pytest.raises(VariantResolutionError):
        resolver.resolve("新古典")
