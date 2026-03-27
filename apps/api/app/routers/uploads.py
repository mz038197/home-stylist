"""上傳 API 路由。"""

from __future__ import annotations

from io import BytesIO
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from PIL import Image, UnidentifiedImageError

from app.services.storage import StorageClient, build_storage_client

router = APIRouter(prefix="/api/v1/uploads", tags=["uploads"])

_ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}
_MAX_LONG_EDGE = 4096


def get_storage_client() -> StorageClient:
    return build_storage_client()


@router.post("")
async def upload_image(
    file: UploadFile = File(...),
    storage_client: StorageClient = Depends(get_storage_client),
) -> dict[str, str]:
    """接收圖片並上傳到 object storage。"""

    content_type = file.content_type or ""
    if content_type not in _ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="unsupported file type",
        )

    content = await file.read()

    try:
        with Image.open(BytesIO(content)) as image:
            width, height = image.size
    except (UnidentifiedImageError, OSError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="invalid image data",
        )

    if max(width, height) > _MAX_LONG_EDGE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"image long edge exceeds {_MAX_LONG_EDGE}px",
        )

    ext = {
        "image/jpeg": "jpg",
        "image/png": "png",
        "image/webp": "webp",
    }[content_type]
    key = f"uploads/{uuid4().hex}.{ext}"

    storage_client.put_object(key=key, content=content, content_type=content_type)
    preview_url = storage_client.create_presigned_get_url(key)

    return {"storage_key": key, "preview_url": preview_url}
