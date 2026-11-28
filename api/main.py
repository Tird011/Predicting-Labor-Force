from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse

from .config import settings
from .engine import engine
from .routers import model, system


@asynccontextmanager
async def lifespan(app):
    try:
        engine.load_model()
        engine.load_history()
    except FileNotFoundError:
        pass
    yield


def create_app():
    app = FastAPI(title=settings.app_name, version=settings.version, lifespan=lifespan,
                  docs_url="/docs", openapi_url=f"{settings.api_prefix}/openapi.json")
    app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["GET"], allow_headers=["*"])
    app.add_middleware(GZipMiddleware, minimum_size=1000)

    @app.exception_handler(ValueError)
    async def bad_input(request: Request, error: ValueError):
        return JSONResponse(status_code=422, content={"error": "invalid_input", "detail": str(error)})

    @app.exception_handler(FileNotFoundError)
    async def no_model(request: Request, error: FileNotFoundError):
        return JSONResponse(status_code=503, content={"error": "model_unavailable", "detail": str(error)})

    @app.get("/", include_in_schema=False)
    def root():
        return {"name": settings.app_name, "version": settings.version, "docs": "/docs",
                "api": settings.api_prefix}

    app.include_router(system.router, prefix=settings.api_prefix)
    app.include_router(model.router, prefix=settings.api_prefix)
    return app


app = create_app()
