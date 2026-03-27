"""Project API 路由。"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Callable

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlmodel import Session

from app.db import get_session
from app.jobs.generate_project import generate_project
from app.models.product import Product
from app.models.project import Project, ProjectStatus
from app.services.embeddings import StubImageEmbedder
from app.services.generation.stub_adapter import StubGenerationAdapter
from app.services.image_composer import GoogleNanoBananaComposer
from app.services.product_mapping import ProductMappingService
from app.services.storage import StorageClient, build_storage_client
from app.services.style_classifier import StyleClassifier
from app.services.variant_resolver import VariantResolver
from app.services.vector_store import InMemoryVectorStore, VectorDocument

router = APIRouter(prefix="/api/v1/projects", tags=["projects"])

ROOT_DIR = Path(__file__).resolve().parents[4]
TAXONOMY_PATH = ROOT_DIR / "config" / "taxonomy.yaml"
STYLE_VARIANTS_PATH = ROOT_DIR / "config" / "style_variants.yaml"


class CreateProjectRequest(BaseModel):
    upload_key: str
    questionnaire: dict[str, Any] = Field(default_factory=dict)


class RetryResponse(BaseModel):
    project_id: str
    status: str


def get_storage_client() -> StorageClient:
    return build_storage_client()


def _build_default_products() -> list[Product]:
    return [
        Product(
            id="prod_sofa_mediterranean_1",
            title="地中海雙人沙發",
            price=19900,
            currency="TWD",
            category="sofa",
            style_tags=["地中海", "A", "B", "C"],
            purchase_url="https://example.com/products/prod_sofa_mediterranean_1",
            image_storage_key="products/sofa-med-1.jpg",
        ),
        Product(
            id="prod_art_modern_1",
            title="現代裝飾畫",
            price=3500,
            currency="TWD",
            category="art",
            style_tags=["現代簡約", "A", "B", "C"],
            purchase_url="https://example.com/products/prod_art_modern_1",
            image_storage_key="products/art-modern-1.jpg",
        ),
        Product(
            id="prod_plant_japandi_1",
            title="室內植栽",
            price=1600,
            currency="TWD",
            category="plant",
            style_tags=["侘寂", "A", "B", "C"],
            purchase_url="https://example.com/products/prod_plant_japandi_1",
            image_storage_key="products/plant-japandi-1.jpg",
        ),
    ]


def _build_mapper(products: list[Product]) -> ProductMappingService:
    store = InMemoryVectorStore()
    embedder = StubImageEmbedder(dimension=8)
    store.upsert(
        [
            VectorDocument(
                product_id=p.id,
                embedding=embedder.embed_image(p.image_storage_key.encode("utf-8")),
                category=p.category,
                style_tags=p.style_tags,
            )
            for p in products
        ]
    )
    return ProductMappingService(products=products, vector_store=store)


def _default_runner(session: Session, project_id: str, storage: StorageClient) -> Project:
    classifier = StyleClassifier(TAXONOMY_PATH)
    resolver = VariantResolver(STYLE_VARIANTS_PATH)
    generator = StubGenerationAdapter()
    mapper = _build_mapper(_build_default_products())
    composer = GoogleNanoBananaComposer() if os.getenv("GOOGLE_API_KEY") else None
    return generate_project(
        session=session,
        project_id=project_id,
        classifier=classifier,
        resolver=resolver,
        generator=generator,
        mapper=mapper,
        storage=storage,
        composer=composer,
    )


def get_job_runner() -> Callable[[Session, str, StorageClient], Project]:
    return _default_runner


@router.post("")
def create_project(
    payload: CreateProjectRequest,
    session: Session = Depends(get_session),
    storage: StorageClient = Depends(get_storage_client),
    runner: Callable[[Session, str, StorageClient], Project] = Depends(get_job_runner),
) -> dict[str, str]:
    project = Project(
        status=ProjectStatus.QUEUED,
        input_image_key=payload.upload_key,
        questionnaire_json=payload.questionnaire,
        variants_json=[],
    )
    session.add(project)
    session.commit()
    session.refresh(project)

    result = runner(session, project.id, storage)
    return {"project_id": result.id, "status": result.status.value}


@router.get("/{project_id}")
def get_project(
    project_id: str,
    session: Session = Depends(get_session),
    storage: StorageClient = Depends(get_storage_client),
) -> dict[str, Any]:
    project = session.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="project not found")

    payload: dict[str, Any] = {
        "project_id": project.id,
        "status": project.status.value,
        "primary_style_tag": project.primary_style_tag,
        "variants": [],
        "error_code": project.error_code,
    }

    if project.status == ProjectStatus.READY:
        variants = []
        for variant in project.variants_json:
            preview_key = variant.get("preview_image_key", "")
            variants.append(
                {
                    "style_id": variant.get("style_id"),
                    "preview_image_url": storage.create_presigned_get_url(preview_key)
                    if preview_key
                    else "",
                    "hotspots": variant.get("hotspots", []),
                }
            )
        payload["variants"] = variants

    return payload


@router.post("/{project_id}/retry", response_model=RetryResponse)
def retry_project(
    project_id: str,
    session: Session = Depends(get_session),
    storage: StorageClient = Depends(get_storage_client),
    runner: Callable[[Session, str, StorageClient], Project] = Depends(get_job_runner),
) -> RetryResponse:
    project = session.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="project not found")

    if project.status != ProjectStatus.FAILED:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="only failed project can retry")

    project.status = ProjectStatus.QUEUED
    project.error_code = None
    session.add(project)
    session.commit()

    result = runner(session, project.id, storage)
    return RetryResponse(project_id=result.id, status=result.status.value)
