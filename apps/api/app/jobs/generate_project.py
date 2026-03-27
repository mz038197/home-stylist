"""Project 生成流程 orchestration job。"""

from __future__ import annotations

from typing import Callable

from sqlmodel import Session

from app.models.project import Project, ProjectStatus
from app.services.embeddings import StubImageEmbedder
from app.services.generation.base import GenerationAdapter
from app.services.image_composer import ComposeRequest, GoogleNanoBananaComposer
from app.services.product_mapping import ProductMappingService
from app.services.storage import StorageClient
from app.services.style_classifier import StyleClassifier
from app.services.variant_resolver import VariantResolver


def generate_project(
    *,
    session: Session,
    project_id: str,
    classifier: StyleClassifier,
    resolver: VariantResolver,
    generator: GenerationAdapter,
    mapper: ProductMappingService,
    storage: StorageClient,
    composer: GoogleNanoBananaComposer | None = None,
    on_status_change: Callable[[ProjectStatus], None] | None = None,
) -> Project:
    """執行單一 Project 生成流程。"""

    project = session.get(Project, project_id)
    if project is None:
        raise ValueError(f"project not found: {project_id}")

    project.status = ProjectStatus.GENERATING
    if on_status_change:
        on_status_change(ProjectStatus.GENERATING)
    session.add(project)
    session.commit()
    session.refresh(project)

    try:
        style_description = str(project.questionnaire_json.get("style_description", ""))
        room_type = str(project.questionnaire_json.get("room_type", "unknown"))
        budget_tier = str(project.questionnaire_json.get("budget_tier", "unknown"))
        original_image_bytes = storage.get_object_bytes(project.input_image_key)

        primary_style = classifier.classify(style_description)
        style_ids = resolver.resolve(primary_style)

        project.primary_style_tag = primary_style
        session.add(project)
        session.commit()

        variants_json: list[dict] = []
        success_count = 0

        for style_id in style_ids:
            try:
                generated = generator.generate_variant(
                    original_key=project.input_image_key,
                    style_id=style_id,
                    room_type=room_type,
                    budget_tier=budget_tier,
                )

                hotspot_rows: list[dict] = []
                selected_product_ids: set[str] = set()
                for hotspot in generated.hotspots:
                    query_embedding = StubImageEmbedder().embed_image(
                        hotspot.display_name.encode("utf-8")
                    )
                    mapped = mapper.map_hotspot(
                        hotspot=hotspot,
                        style_id=style_id,
                        query_embedding=query_embedding,
                    )
                    hotspot_rows.append(
                        {
                            "bbox": list(mapped.bbox),
                            "object_type": mapped.object_type,
                            "display_name": mapped.display_name,
                            "product_id": mapped.product_id,
                        }
                    )
                    if mapped.product_id:
                        selected_product_ids.add(mapped.product_id)

                preview_bytes = generated.preview_image_bytes
                if composer is not None and selected_product_ids:
                    selected_products = [
                        product for product in mapper.products if product.id in selected_product_ids
                    ]
                    preview_bytes = composer.compose(
                        ComposeRequest(
                            original_image_bytes=original_image_bytes,
                            style_id=style_id,
                            products=selected_products,
                        )
                    )

                preview_key = f"results/{project.id}/{style_id}.png"
                storage.put_object(
                    key=preview_key,
                    content=preview_bytes,
                    content_type="image/png",
                )

                variants_json.append(
                    {
                        "style_id": style_id,
                        "preview_image_key": preview_key,
                        "hotspots": hotspot_rows,
                    }
                )
                success_count += 1

            except Exception:
                # 部分成功：單一變體失敗不立即讓整筆 project 失敗。
                continue

        if success_count == 0:
            project.status = ProjectStatus.FAILED
            project.error_code = "GENERATION_FAILED"
        else:
            project.status = ProjectStatus.READY
            project.error_code = None
            project.variants_json = variants_json

    except Exception as exc:
        project.status = ProjectStatus.FAILED
        project.error_code = type(exc).__name__

    session.add(project)
    session.commit()
    session.refresh(project)
    return project
