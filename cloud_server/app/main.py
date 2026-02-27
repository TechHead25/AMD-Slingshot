from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from cloud_server.app.database import Base, engine
from cloud_server.app.routes import router

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Smart Pest Edge Trap Cloud", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

dashboard_dir = Path(__file__).resolve().parents[1] / "dashboard"
app.mount("/dashboard/static", StaticFiles(directory=dashboard_dir), name="dashboard-static")
app.include_router(router)


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse(url="/dashboard")


@app.get("/dashboard", include_in_schema=False)
def dashboard() -> FileResponse:
    return FileResponse(dashboard_dir / "index.html")
