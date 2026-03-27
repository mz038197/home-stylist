"""API 路由套件。"""

from .projects import router as projects_router
from .uploads import router as uploads_router

__all__ = ["uploads_router", "projects_router"]
