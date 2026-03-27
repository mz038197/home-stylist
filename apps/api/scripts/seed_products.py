"""將 seed 商品寫入 Chroma 向量索引。"""

from __future__ import annotations

from app.models.product import Product
from app.services.embeddings import StubImageEmbedder
from app.services.vector_store import ChromaVectorStore, VectorDocument


SEED_PRODUCTS: list[Product] = [
    Product(
        id="prod_sofa_mediterranean_1",
        title="地中海雙人沙發",
        price=19900,
        currency="TWD",
        category="sofa",
        style_tags=["地中海"],
        purchase_url="https://example.com/products/prod_sofa_mediterranean_1",
        image_storage_key="products/sofa-med-1.jpg",
    ),
    Product(
        id="prod_lamp_japandi_1",
        title="侘寂立燈",
        price=5900,
        currency="TWD",
        category="lamp",
        style_tags=["侘寂"],
        purchase_url="https://example.com/products/prod_lamp_japandi_1",
        image_storage_key="products/lamp-japandi-1.jpg",
    ),
    Product(
        id="prod_rug_modern_1",
        title="現代簡約地毯",
        price=4200,
        currency="TWD",
        category="rug",
        style_tags=["現代簡約"],
        purchase_url="https://example.com/products/prod_rug_modern_1",
        image_storage_key="products/rug-modern-1.jpg",
    ),
]


def main() -> None:
    embedder = StubImageEmbedder(dimension=8)
    store = ChromaVectorStore()

    docs: list[VectorDocument] = []
    for product in SEED_PRODUCTS:
        embedding = embedder.embed_image(product.image_storage_key.encode("utf-8"))
        docs.append(
            VectorDocument(
                product_id=product.id,
                embedding=embedding,
                category=product.category,
                style_tags=product.style_tags,
            )
        )

    store.upsert(docs)
    print(f"seeded {len(docs)} products to chroma")


if __name__ == "__main__":
    main()
