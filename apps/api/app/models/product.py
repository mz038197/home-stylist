"""商品資料模型（seed/索引用）。"""

from __future__ import annotations

from sqlmodel import SQLModel


class Product(SQLModel, table=False):
    """商品結構（MVP 先以 seed + 索引為主）。"""

    id: str
    title: str
    price: float
    currency: str
    category: str
    style_tags: list[str]
    purchase_url: str
    image_storage_key: str
