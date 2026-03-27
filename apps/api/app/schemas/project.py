"""Project 相關 API schema。"""

from enum import Enum

from pydantic import BaseModel, Field, field_validator


class StyleVariantId(str, Enum):
    """三種變體識別碼。"""

    A = "A"
    B = "B"
    C = "C"


class ObjectType(str, Enum):
    """MVP 支援物件類型。"""

    SOFA = "sofa"
    RUG = "rug"
    LAMP = "lamp"
    ART = "art"
    CUSHION = "cushion"
    PLANT = "plant"


class ProjectStatus(str, Enum):
    """Project 任務狀態。"""

    QUEUED = "queued"
    GENERATING = "generating"
    READY = "ready"
    FAILED = "failed"


class Hotspot(BaseModel):
    """可點擊熱區。"""

    bbox: tuple[float, float, float, float] = Field(
        description="正規化座標 (x_min, y_min, x_max, y_max)，範圍 0~1"
    )
    object_type: ObjectType
    display_name: str = Field(min_length=1)
    product_id: str | None = None

    @field_validator("bbox")
    @classmethod
    def validate_bbox(cls, value: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
        x_min, y_min, x_max, y_max = value

        if not all(0.0 <= v <= 1.0 for v in value):
            raise ValueError("bbox values must be between 0.0 and 1.0")

        if x_min >= x_max or y_min >= y_max:
            raise ValueError("bbox min values must be less than max values")

        return value


class StyleVariant(BaseModel):
    """單一風格變體結果。"""

    style_id: StyleVariantId
    preview_image_url: str = Field(min_length=1)
    hotspots: list[Hotspot] = Field(default_factory=list)


class ProjectResult(BaseModel):
    """Project 完整結果。"""

    project_id: str = Field(min_length=1)
    status: ProjectStatus
    variants: list[StyleVariant] = Field(default_factory=list)
