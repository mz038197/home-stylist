"""Google Nano Banana Pro 合成服務（官方 SDK）。"""

from __future__ import annotations

import base64
import os
from dataclasses import dataclass

from google import genai
from google.genai import types as genai_types

from app.models.product import Product


@dataclass
class ComposeRequest:
    original_image_bytes: bytes
    style_id: str
    products: list[Product]


class GoogleNanoBananaComposer:
    """使用官方 Google SDK，將商品合成到原始空間照。"""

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

        client = genai.Client(api_key=self.api_key, http_options={"base_url": self.api_base})
        prompt = self._build_prompt(request.style_id, request.products)
        response = client.models.generate_content(
            model=self.model,
            contents=[
                prompt,
                genai_types.Part.from_bytes(
                    data=request.original_image_bytes,
                    mime_type="image/png",
                ),
            ],
            config=genai_types.GenerateContentConfig(response_modalities=["IMAGE"]),
        )

        try:
            for candidate in response.candidates or []:
                for part in candidate.content.parts or []:
                    inline = getattr(part, "inline_data", None)
                    if not inline:
                        continue
                    data = inline.data
                    if isinstance(data, bytes):
                        return data
                    if isinstance(data, str):
                        return base64.b64decode(data)
            raise RuntimeError("no inline image returned from Google model")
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
