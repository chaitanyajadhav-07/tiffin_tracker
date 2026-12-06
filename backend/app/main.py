from contextlib import asynccontextmanager
import mimetypes
import os
from fastapi import FastAPI, HTTPException

mimetypes.add_type("application/manifest+json", ".webmanifest")
mimetypes.add_type("application/javascript", ".js")
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from . import models  # noqa: F401  (registers tables)
from .auth import seed_default_user
from .database import BASE_DIR, Base, SessionLocal, engine, ensure_schema_upgrades
from .routers import auth, billing, customers, payments, reports, tiffin

FRONTEND_DIST = os.path.join(os.path.dirname(BASE_DIR), "frontend", "dist")
_RESERVED_PREFIXES = ("auth", "customers", "tiffin", "billing", "payments", "reports", "health", "docs", "redoc", "openapi.json")


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    ensure_schema_upgrades()
    with SessionLocal() as db:
        seed_default_user(db)
    yield


app = FastAPI(title="TiffinTrack", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
for r in (auth, customers, tiffin, billing, payments, reports):
    app.include_router(r.router)


@app.get("/health")
def health():
    return {"status": "ok"}


if os.path.isfile(os.path.join(FRONTEND_DIST, "index.html")):
    assets_dir = os.path.join(FRONTEND_DIST, "assets")
    if os.path.isdir(assets_dir):
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    dist_root = os.path.realpath(FRONTEND_DIST)

    @app.get("/", include_in_schema=False)
    def serve_index():
        return FileResponse(os.path.join(dist_root, "index.html"))

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        first_seg = full_path.split("/", 1)[0]
        if first_seg in _RESERVED_PREFIXES:
            raise HTTPException(404, "Not found")
        candidate = os.path.realpath(os.path.join(dist_root, full_path))
        if candidate.startswith(dist_root + os.sep) and os.path.isfile(candidate):
            return FileResponse(candidate)
        return FileResponse(os.path.join(dist_root, "index.html"))
