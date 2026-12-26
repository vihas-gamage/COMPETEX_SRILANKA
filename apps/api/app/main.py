import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

# Ensure repo root (workers/, evals/) is importable
_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from app.api.v1.admin import router as admin_router  # noqa: E402
from app.api.v1.auth import router as auth_router  # noqa: E402
from app.api.v1.public import router as public_router  # noqa: E402
from app.api.v1.submissions import router as submissions_router  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.core.database import Base, engine, ensure_status_view  # noqa: E402
from app.core.errors import register_exception_handlers  # noqa: E402
from app.core.logging import RequestContextMiddleware, configure_logging  # noqa: E402


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await ensure_status_view(conn)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="COMPETEX Sri Lanka API",
        description="Sri Lanka's Competition Discovery & Intelligence Platform REST API (Asia/Colombo).",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_exception_handlers(app)

    uploads_dir = settings.upload_path
    app.mount("/uploads", StaticFiles(directory=str(uploads_dir)), name="uploads")

    @app.get("/health", tags=["Health"])
    async def health():
        return {"status": "ok", "service": "competex-api", "env": settings.app_env}

    @app.get("/ready", tags=["Health"])
    async def ready():
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return {"status": "ready", "database": "connected"}

    app.include_router(public_router, prefix="/api/v1")
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(submissions_router, prefix="/api/v1")
    app.include_router(admin_router, prefix="/api/v1")

    return app


app = create_app()
