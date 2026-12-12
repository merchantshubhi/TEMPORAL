"""Application entry point: builds the FastAPI app and wires routers together."""
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.routers import entities, episodes, query

@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    # Day 2: build the store from settings.store_backend (networkx now, neo4j on Day 8).
    app.state.store = None
    app.state.settings = settings
    yield
    # Day 8: close database connections here.

app = FastAPI(
    title="Temporal KG Memory Service",
    version="0.1.0",
    description="Time-aware knowledge-graph memory for LLM agents.",
    lifespan=lifespan,
)

app.include_router(episodes.router, prefix="/episodes", tags=["episodes"])
app.include_router(query.router, prefix="/query", tags=["query"])
app.include_router(entities.router, prefix="/entity", tags=["entities"])

@app.get("/health", tags=["meta"])
def health() -> dict[str, str]:
    return {"status": "ok", "backend": get_settings().store_backend}

@app.exception_handler(LookupError)
async def not_found_handler(_: Request, exc: LookupError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(exc)})