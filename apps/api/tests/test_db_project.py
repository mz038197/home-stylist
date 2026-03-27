from sqlmodel import Session, SQLModel, create_engine, select

from app.models.project import Project, ProjectStatus


def test_project_persist_variants_json() -> None:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    SQLModel.metadata.create_all(engine)

    project = Project(
        status=ProjectStatus.QUEUED,
        input_image_key="uploads/room-1.jpg",
        questionnaire_json={"room_type": "living_room", "budget_tier": "mid"},
        variants_json=[
            {
                "style_id": "A",
                "preview_image_key": "results/a.jpg",
                "hotspots": [{"bbox": [0.1, 0.1, 0.4, 0.5], "object_type": "sofa"}],
            },
            {
                "style_id": "B",
                "preview_image_key": "results/b.jpg",
                "hotspots": [],
            },
            {
                "style_id": "C",
                "preview_image_key": "results/c.jpg",
                "hotspots": [],
            },
        ],
    )

    with Session(engine) as session:
        session.add(project)
        session.commit()

        found = session.exec(select(Project).where(Project.id == project.id)).one()
        assert found.status == ProjectStatus.QUEUED
        assert found.input_image_key == "uploads/room-1.jpg"
        assert len(found.variants_json) == 3
        assert found.variants_json[0]["preview_image_key"] == "results/a.jpg"
