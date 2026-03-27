"""商品映射：規則篩選 + 向量精排。"""

from __future__ import annotations

from dataclasses import dataclass

from app.models.product import Product
from app.services.generation.base import GeneratedHotspot
from app.services.vector_store import InMemoryVectorStore


@dataclass
class MappedHotspot:
    """映射後熱區（可空 product_id）。"""

    bbox: tuple[float, float, float, float]
    object_type: str
    display_name: str
    product_id: str | None


class ProductMappingService:
    """以 category/style 規則先篩，再用向量排序挑選商品。"""

    def __init__(self, *, products: list[Product], vector_store: InMemoryVectorStore) -> None:
        self._products = products
        self._vector_store = vector_store
        self.no_candidate_count = 0

    @property
    def products(self) -> list[Product]:
        return self._products

    def map_hotspot(
        self,
        *,
        hotspot: GeneratedHotspot,
        style_id: str,
        query_embedding: list[float],
    ) -> MappedHotspot:
        candidates = [
            product
            for product in self._products
            if product.category == hotspot.object_type.value and style_id in product.style_tags
        ]

        if not candidates:
            self.no_candidate_count += 1
            return MappedHotspot(
                bbox=hotspot.bbox,
                object_type=hotspot.object_type.value,
                display_name=hotspot.display_name,
                product_id=None,
            )

        ranked_ids = self._vector_store.query(
            embedding=query_embedding,
            category=hotspot.object_type.value,
            style_id=style_id,
            top_k=max(1, len(candidates)),
        )

        candidate_ids = {product.id for product in candidates}
        chosen_id = next((pid for pid in ranked_ids if pid in candidate_ids), candidates[0].id)

        return MappedHotspot(
            bbox=hotspot.bbox,
            object_type=hotspot.object_type.value,
            display_name=hotspot.display_name,
            product_id=chosen_id,
        )
