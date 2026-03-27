from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image

from app.main import app
from app.routers.uploads import get_storage_client


class FakeStorageClient:
    def __init__(self) -> None:
        self.saved: list[tuple[str, bytes, str]] = []

    def put_object(self, key: str, content: bytes, content_type: str) -> None:
        self.saved.append((key, content, content_type))

    def create_presigned_get_url(self, key: str, expires_in: int = 3600) -> str:
        return f"https://example.local/{key}?exp={expires_in}"


def _make_image_bytes(fmt: str, size: tuple[int, int]) -> bytes:
    image = Image.new("RGB", size=size, color=(220, 220, 220))
    buffer = BytesIO()
    image.save(buffer, format=fmt)
    return buffer.getvalue()


def test_upload_image_success() -> None:
    fake = FakeStorageClient()
    app.dependency_overrides[get_storage_client] = lambda: fake
    client = TestClient(app)

    content = _make_image_bytes("PNG", (800, 600))
    response = client.post(
        "/api/v1/uploads",
        files={"file": ("room.png", content, "image/png")},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["storage_key"].startswith("uploads/")
    assert body["storage_key"].endswith(".png")
    assert "preview_url" in body
    assert len(fake.saved) == 1

    app.dependency_overrides.clear()


def test_upload_image_rejects_unsupported_mime() -> None:
    fake = FakeStorageClient()
    app.dependency_overrides[get_storage_client] = lambda: fake
    client = TestClient(app)

    response = client.post(
        "/api/v1/uploads",
        files={"file": ("room.gif", b"GIF89a", "image/gif")},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "unsupported file type"

    app.dependency_overrides.clear()


def test_upload_image_rejects_too_large_long_edge() -> None:
    fake = FakeStorageClient()
    app.dependency_overrides[get_storage_client] = lambda: fake
    client = TestClient(app)

    content = _make_image_bytes("PNG", (5000, 1000))
    response = client.post(
        "/api/v1/uploads",
        files={"file": ("room.png", content, "image/png")},
    )

    assert response.status_code == 400
    assert "long edge exceeds" in response.json()["detail"]

    app.dependency_overrides.clear()
