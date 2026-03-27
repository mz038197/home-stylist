"""風格分類服務（規則優先）。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


class StyleClassifier:
    """將使用者描述映射到單一 canonical 風格標籤。"""

    def __init__(self, taxonomy_path: str | Path) -> None:
        self.taxonomy_path = Path(taxonomy_path)
        payload = self._load_taxonomy(self.taxonomy_path)
        self.styles: list[dict[str, Any]] = payload["styles"]
        self.default_style_id: str = payload["default_style_id"]

    def classify(self, text: str) -> str:
        normalized = text.strip().lower()
        if not normalized:
            return self.default_style_id

        for style in self.styles:
            style_id = str(style["id"])
            aliases = [str(a).lower() for a in style.get("aliases", [])]
            # 規則優先：先比對 canonical 名稱，再比對 aliases。
            if style_id.lower() in normalized:
                return style_id
            if any(alias in normalized for alias in aliases):
                return style_id

        # MVP 採固定 fallback，避免分類空值阻塞流程。
        return self.default_style_id

    @staticmethod
    def _load_taxonomy(path: Path) -> dict[str, Any]:
        with path.open("r", encoding="utf-8") as file:
            payload = yaml.safe_load(file) or {}

        styles = payload.get("styles")
        default_style_id = payload.get("default_style_id")

        if not isinstance(styles, list) or len(styles) < 1:
            raise ValueError("taxonomy styles must be a non-empty list")
        if not isinstance(default_style_id, str) or not default_style_id.strip():
            raise ValueError("taxonomy default_style_id must be a non-empty string")

        return payload
