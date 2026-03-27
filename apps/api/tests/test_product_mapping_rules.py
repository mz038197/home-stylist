from app.models.product import Product
from app.schemas.project import ObjectType
from app.services.generation.base import GeneratedHotspot
from app.services.product_mapping import ProductMappingService
from app.services.vector_store import InMemoryVectorStore, VectorDocument


def test_vector_query_with_category_and_style_filter() -> None:
    store = InMemoryVectorStore()
    docs = [
        VectorDocument(
            product_id="sofa_med_1",
            embedding=[1.0, 0.0, 0.0],
            category="sofa",
            style_tags=["地中海"],
        ),
        VectorDocument(
            product_id="sofa_modern_1",
            embedding=[0.0, 1.0, 0.0],
            category="sofa",
            style_tags=["現代簡約"],
        ),
        VectorDocument(
            product_id="lamp_med_1",
            embedding=[0.9, 0.0, 0.0],
            category="lamp",
            style_tags=["地中海"],
        ),
    ]
    store.upsert(docs)

    result = store.query(
        embedding=[0.95, 0.0, 0.0],
        category="sofa",
        style_id="地中海",
        top_k=1,
    )

    assert result == ["sofa_med_1"]


def test_product_mapping_prefers_vector_rerank_within_candidates() -> None:
    store = InMemoryVectorStore()
    store.upsert(
        [
            VectorDocument(
                product_id="sofa_med_1",
                embedding=[1.0, 0.0, 0.0],
                category="sofa",
                style_tags=["地中海"],
            ),
            VectorDocument(
                product_id="sofa_med_2",
                embedding=[0.0, 1.0, 0.0],
                category="sofa",
                style_tags=["地中海"],
            ),
        ]
    )

    products = [
        Product(
            id="sofa_med_1",
            title="地中海沙發 1",
            price=10000,
            currency="TWD",
            category="sofa",
            style_tags=["地中海"],
            purchase_url="https://example.com/p1",
            image_storage_key="products/p1.jpg",
        ),
        Product(
            id="sofa_med_2",
            title="地中海沙發 2",
            price=12000,
            currency="TWD",
            category="sofa",
            style_tags=["地中海"],
            purchase_url="https://example.com/p2",
            image_storage_key="products/p2.jpg",
        ),
    ]

    service = ProductMappingService(products=products, vector_store=store)
    hotspot = GeneratedHotspot(
        bbox=(0.1, 0.2, 0.5, 0.7),
        object_type=ObjectType.SOFA,
        display_name="沙發",
    )

    mapped = service.map_hotspot(
        hotspot=hotspot,
        style_id="地中海",
        query_embedding=[0.0, 0.9, 0.0],
    )

    assert mapped.product_id == "sofa_med_2"


def test_product_mapping_returns_none_when_no_candidates() -> None:
    store = InMemoryVectorStore()
    products = [
        Product(
            id="lamp_med_1",
            title="地中海立燈",
            price=3000,
            currency="TWD",
            category="lamp",
            style_tags=["地中海"],
            purchase_url="https://example.com/l1",
            image_storage_key="products/l1.jpg",
        )
    ]

    service = ProductMappingService(products=products, vector_store=store)
    hotspot = GeneratedHotspot(
        bbox=(0.2, 0.2, 0.4, 0.5),
        object_type=ObjectType.SOFA,
        display_name="沙發",
    )

    mapped = service.map_hotspot(
        hotspot=hotspot,
        style_id="地中海",
        query_embedding=[1.0, 0.0, 0.0],
    )

    assert mapped.product_id is None
    assert service.no_candidate_count == 1
