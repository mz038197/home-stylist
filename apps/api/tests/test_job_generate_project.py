from sqlmodel import Session, SQLModel, create_engine

from app.jobs.generate_project import generate_project
from app.models.product import Product
from app.models.project import Project, ProjectStatus
from app.schemas.project import ObjectType
from app.services.generation.base import GeneratedHotspot, GeneratedVariant
from app.services.product_mapping import ProductMappingService
from app.services.vector_store import InMemoryVectorStore, VectorDocument


class FakeClassifier:
    def classify(self, text: str) -> str:
        _ = text
        return "地中海"


class FakeResolver:
    def resolve(self, primary_style_id: str) -> tuple[str, str, str]:
        assert primary_style_id == "地中海"
        return ("A", "B", "C")


class AlwaysFailResolver:
    def resolve(self, primary_style_id: str) -> tuple[str, str, str]:
        _ = primary_style_id
        raise RuntimeError("resolver boom")


class FakeGenerator:
    def __init__(self, fail_style: str | None = None) -> None:
        self.fail_style = fail_style

    def generate_variant(
        self,
        *,
        original_key: str,
        style_id: str,
        room_type: str,
        budget_tier: str,
    ) -> GeneratedVariant:
        _ = (original_key, room_type, budget_tier)
        if self.fail_style == style_id:
            raise RuntimeError("single style failed")

        hotspots = [
            GeneratedHotspot(
                bbox=(0.1, 0.2, 0.6, 0.8),
                object_type=ObjectType.SOFA,
                display_name=f"sofa-{style_id}",
            )
        ]
        return GeneratedVariant(style_id=style_id, preview_image_bytes=b"png", hotspots=hotspots)


class FakeStorage:
    def __init__(self) -> None:
        self.saved: list[str] = []

    def put_object(self, key: str, content: bytes, content_type: str) -> None:
        _ = (content, content_type)
        self.saved.append(key)

    def get_object_bytes(self, key: str) -> bytes:
        _ = key
        return b"original-image-bytes"


def _build_mapping_service() -> ProductMappingService:
    store = InMemoryVectorStore()
    store.upsert(
        [
            VectorDocument(
                product_id="sofa_a",
                embedding=[1.0, 0.0, 0.0],
                category="sofa",
                style_tags=["A", "B", "C"],
            )
        ]
    )
    products = [
        Product(
            id="sofa_a",
            title="Sofa",
            price=100,
            currency="TWD",
            category="sofa",
            style_tags=["A", "B", "C"],
            purchase_url="https://example.com/sofa",
            image_storage_key="products/sofa.jpg",
        )
    ]
    return ProductMappingService(products=products, vector_store=store)


def _prepare_project(session: Session) -> Project:
    project = Project(
        status=ProjectStatus.QUEUED,
        input_image_key="uploads/r1.png",
        questionnaire_json={
            "style_description": "淡淡的藍搭配皎潔的白",
            "room_type": "living_room",
            "budget_tier": "mid",
        },
        variants_json=[],
    )
    session.add(project)
    session.commit()
    session.refresh(project)
    return project


def test_generate_project_ready_with_partial_success() -> None:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        project = _prepare_project(session)

        observed: list[ProjectStatus] = []
        result = generate_project(
            session=session,
            project_id=project.id,
            classifier=FakeClassifier(),
            resolver=FakeResolver(),
            generator=FakeGenerator(fail_style="B"),
            mapper=_build_mapping_service(),
            storage=FakeStorage(),
            on_status_change=lambda s: observed.append(s),
        )

        assert ProjectStatus.GENERATING in observed
        assert result.status == ProjectStatus.READY
        assert result.primary_style_tag == "地中海"
        assert len(result.variants_json) == 2  # B 失敗但 A/C 成功


def test_generate_project_failed_when_resolver_raises() -> None:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        project = _prepare_project(session)

        result = generate_project(
            session=session,
            project_id=project.id,
            classifier=FakeClassifier(),
            resolver=AlwaysFailResolver(),
            generator=FakeGenerator(),
            mapper=_build_mapping_service(),
            storage=FakeStorage(),
        )

        assert result.status == ProjectStatus.FAILED
        assert result.error_code == "RuntimeError"
        # 對齊規格：保留輸入 key
        assert result.input_image_key == "uploads/r1.png"
