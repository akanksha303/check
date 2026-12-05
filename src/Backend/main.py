from contextlib import asynccontextmanager
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.BackendBackendBackend.api import clients, compliance_audit, portfolios, simulation
from src.BackendBackendBackend.config import settings
from src.BackendBackendBackend.db.session import init_db


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)

allowed_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(clients.router)
app.include_router(portfolios.router)
app.include_router(simulation.router)
app.include_router(compliance_audit.router)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}