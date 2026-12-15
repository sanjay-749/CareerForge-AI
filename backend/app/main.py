"""FastAPI application entrypoint for CareerForge AI."""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address

from app.api.routes import analyses, auth, dashboard, exports, interview, jobs, resumes
from app.core.config import settings
from app.core.database import Base, engine
from app.models import models  # noqa: F401 - register ORM tables

logger = logging.getLogger(__name__)

limiter = Limiter(key_func=get_remote_address, default_limits=["180/minute"])


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Intelligent Resume Analyzer, Semantic Job Matching & Interview Preparation Platform",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(_request: Request, exc: Exception):
    logger.exception("Unhandled exception: %s", exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected internal error occurred. Please try again."},
    )


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok", "app": settings.APP_NAME, "environment": settings.APP_ENV}


prefix = settings.API_V1_PREFIX
app.include_router(auth.router, prefix=prefix)
app.include_router(resumes.router, prefix=prefix)
app.include_router(jobs.router, prefix=prefix)
app.include_router(analyses.router, prefix=prefix)
app.include_router(interview.router, prefix=prefix)
app.include_router(exports.router, prefix=prefix)
app.include_router(dashboard.router, prefix=prefix)
