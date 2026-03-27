"""FastAPI 入口。"""

from fastapi import FastAPI

from app.db import create_db_and_tables
from app.routers import projects_router, uploads_router

app = FastAPI(
    title="Home Stylist API",
    version="0.1.0",
    description="軟裝風格預覽與可購買熱區 MVP",
)

app.include_router(uploads_router)
app.include_router(projects_router)


@app.on_event("startup")
def on_startup() -> None:
    create_db_and_tables()


@app.get("/health")
def health() -> dict[str, str]:
    """存活檢查。"""
    return {"status": "ok"}
