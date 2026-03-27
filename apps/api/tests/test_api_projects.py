from collections.abc import Generator

from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from app.db import get_session
from app.main import app
from app.models.project import Project, ProjectStatus
from app.routers.projects import get_job_runner, get_storage_client

TEST_ENGINE = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
SQLModel.metadata.create_all(TEST_ENGINE)


class FakeStorage:
    def __init__(self) -> None:
        self.saved_keys: list[str] = []

    def put_object(self, key: str, content: bytes, content_type: str) -> None:
        _ = (content, content_type)
        self.saved_keys.append(key)

    def create_presigned_get_url(self, key: str, expires_in: int = 3600) -> str:
        return f"https://example.local/{key}?exp={expires_in}"

    def get_object_bytes(self, key: str) -> bytes:
        _ = key
        return b"original-image-bytes"


def _session_override() -> Generator[Session, None, None]:
    with Session(TEST_ENGINE) as session:
        yield session


def test_create_then_get_project_ready() -> None:
    app.dependency_overrides[get_session] = _session_override
    app.dependency_overrides[get_storage_client] = lambda: FakeStorage()

    client = TestClient(app)

    create_res = client.post(
        "/api/v1/projects",
        json={
            "upload_key": "uploads/room.png",
            "questionnaire": {
                "style_description": "淡淡的藍搭配皎潔的白",
                "room_type": "living_room",
                "budget_tier": "mid",
            },
        },
    )
    assert create_res.status_code == 200
    project_id = create_res.json()["project_id"]

    get_res = client.get(f"/api/v1/projects/{project_id}")
    assert get_res.status_code == 200
    payload = get_res.json()
    assert payload["status"] == "ready"
    assert len(payload["variants"]) >= 1

    app.dependency_overrides.clear()


def test_failed_retry_to_ready() -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)

    def session_override() -> Generator[Session, None, None]:
        with Session(engine) as session:
            yield session

    call_count = {"n": 0}

    def runner(session: Session, project_id: str, storage: FakeStorage) -> Project:
        _ = storage
        project = session.get(Project, project_id)
        assert project is not None
        call_count["n"] += 1
        project.status = ProjectStatus.FAILED if call_count["n"] == 1 else ProjectStatus.READY
        project.error_code = "GENERATION_FAILED" if call_count["n"] == 1 else None
        if project.status == ProjectStatus.READY:
            project.variants_json = [
                {
                    "style_id": "A",
                    "preview_image_key": "results/p.png",
                    "hotspots": [],
                }
            ]
        session.add(project)
        session.commit()
        session.refresh(project)
        return project

    app.dependency_overrides[get_session] = session_override
    app.dependency_overrides[get_storage_client] = lambda: FakeStorage()
    app.dependency_overrides[get_job_runner] = lambda: runner

    client = TestClient(app)

    create_res = client.post(
        "/api/v1/projects",
        json={"upload_key": "uploads/room.png", "questionnaire": {}},
    )
    assert create_res.status_code == 200
    project_id = create_res.json()["project_id"]

    failed_res = client.get(f"/api/v1/projects/{project_id}")
    assert failed_res.status_code == 200
    assert failed_res.json()["status"] == "failed"

    retry_res = client.post(f"/api/v1/projects/{project_id}/retry")
    assert retry_res.status_code == 200
    assert retry_res.json()["status"] == "ready"

    ready_res = client.get(f"/api/v1/projects/{project_id}")
    assert ready_res.status_code == 200
    assert ready_res.json()["status"] == "ready"

    app.dependency_overrides.clear()
