"""三風格變體解析服務。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


class VariantResolutionError(Exception):
    """無法解析三個有效變體時拋出。"""


class VariantResolver:
    """將主風格解析為三個互異 style_id。"""

    def __init__(self, config_path: str | Path) -> None:
        self.config_path = Path(config_path)
        payload = self._load_config(self.config_path)

        self._mapping: dict[str, tuple[str, str]] = {}
        for row in payload["variants"]:
            primary = str(row["primary"])
            alternatives = row["alternatives"]
            if not isinstance(alternatives, list) or len(alternatives) != 2:
                raise ValueError("each variant row must provide exactly 2 alternatives")

            alt_a = str(alternatives[0])
            alt_b = str(alternatives[1])
            self._mapping[primary] = (alt_a, alt_b)

    def resolve(self, primary_style_id: str) -> tuple[str, str, str]:
        if primary_style_id not in self._mapping:
            raise VariantResolutionError(
                f"primary style '{primary_style_id}' is not configured in style_variants.yaml"
            )

        alt_a, alt_b = self._mapping[primary_style_id]
        result = (primary_style_id, alt_a, alt_b)

        if len(set(result)) != 3:
            raise VariantResolutionError(
                f"resolved variants must be distinct, got: {result}"
            )

        return result

    @staticmethod
    def _load_config(path: Path) -> dict[str, Any]:
        with path.open("r", encoding="utf-8") as file:
            payload = yaml.safe_load(file) or {}

        rows = payload.get("variants")
        if not isinstance(rows, list) or len(rows) < 1:
            raise ValueError("style variants config must contain a non-empty 'variants' list")

        return payload
