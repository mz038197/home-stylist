"""Google Nano Banana Pro 合成服務。"""

from __future__ import annotations

import base64
import os
from dataclasses import dataclass

import httpx

from app.models.product import Product


@dataclass
class ComposeRequest:
    original_image_bytes: bytes
    style_id: str
    products: list[Product]


class GoogleNanoBananaComposer:
    """呼叫 Google 影像模型，將商品合成到原始空間照。"""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        model: str | None = None,
        api_base: str | None = None,
    ) -> None:
        self.api_key = api_key or os.getenv("GOOGLE_API_KEY", "")
        self.model = model or os.getenv("GOOGLE_IMAGE_MODEL", "nano-banana-pro")
        self.api_base = api_base or os.getenv(
            "GOOGLE_API_BASE",
            "https://generativelanguage.googleapis.com/v1beta",
        )

    def compose(self, request: ComposeRequest) -> bytes:
        if not self.api_key:
            raise RuntimeError("GOOGLE_API_KEY is required for image composition")

        endpoint = f"{self.api_base}/models/{self.model}:generateContent?key={self.api_key}"
        prompt = self._build_prompt(request.style_id, request.products)
        image_b64 = base64.b64encode(request.original_image_bytes).decode("utf-8")

        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt},
                        {
                            "inline_data": {
                                "mime_type": "image/png",
                                "data": image_b64,
                            }
                        },
                    ]
                }
            ]
        }

        with httpx.Client(timeout=60.0) as client:
            response = client.post(endpoint, json=payload)
            response.raise_for_status()
            data = response.json()

        try:
            candidates = data["candidates"]
            parts = candidates[0]["content"]["parts"]
            inline = next(p["inline_data"] for p in parts if "inline_data" in p)
            return base64.b64decode(inline["data"])
        except Exception as exc:  # pragma: no cover
            raise RuntimeError("Google image composition response parse failed") from exc

    @staticmethod
    def _build_prompt(style_id: str, products: list[Product]) -> str:
        product_lines = "\n".join(
            f"- {p.title} ({p.category})"
            for p in products
        )
        return (
            "你是室內軟裝設計助手。"
            f"請將以下商品自然地合成到空間照片中，風格為「{style_id}」。\n"
            "要求：透視、光影、比例要合理，不要破壞原空間結構。\n"
            "商品清單：\n"
            f"{product_lines}"
        )
