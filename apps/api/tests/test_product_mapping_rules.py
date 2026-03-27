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
