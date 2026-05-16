import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.database import init_db
from app.routes import (
    characters_router,
    prompts_router,
    generations_router,
    orchestrator_router,
    sessions_router,
)


@asynccontextmanager
async def lifespan(application: FastAPI):
    data_dir = os.environ.get("DATA_DIR", "/data")
    os.makedirs(data_dir, exist_ok=True)
    await init_db()
    yield


app = FastAPI(
    title="Master Prompt Engine",
    description="Character Consistency Engine for AI Art Generation",
    version="1.0.0",
    lifespan=lifespan,
)

# Disable CORS. Do not remove this for full-stack development.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

app.include_router(characters_router)
app.include_router(prompts_router)
app.include_router(generations_router)
app.include_router(orchestrator_router)
app.include_router(sessions_router)


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}


# Serve frontend static files if the dist directory exists
STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
if STATIC_DIR.is_dir():
    app.mount("/assets", StaticFiles(directory=str(STATIC_DIR / "assets")), name="static-assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        file_path = STATIC_DIR / full_path
        if file_path.is_file():
            return FileResponse(str(file_path))
        return FileResponse(str(STATIC_DIR / "index.html"))
