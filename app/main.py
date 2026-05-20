"""
Face Verification Middleware
----------------------------
Receives a base64 image, compares it against all enrolled
visual faces in BioStar2, returns user_id or no_authentication.

Stack: FastAPI + InsightFace (ArcFace buffalo_l)
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

from app.cache import EmbeddingCache
from app.matcher import FaceMatcher
from app.models import VerifyRequest, VerifyResponse
from app.scheduler import start_scheduler

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)

cache = EmbeddingCache()
matcher = FaceMatcher(cache)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """On startup: build embedding cache, then refresh every N minutes."""
    logger.info("Loading InsightFace model...")
    matcher.load_model()

    logger.info("Building initial embedding cache from BioStar2...")
    await cache.refresh()
    logger.info(f"Cache ready — {cache.size()} enrolled faces loaded.")

    scheduler = start_scheduler(cache)
    yield
    scheduler.shutdown()


app = FastAPI(
    title="Face Verification API",
    description="1:N face identification against BioStar2 enrolled users",
    version="1.0.0",
    lifespan=lifespan,
)


@app.post("/verify", response_model=VerifyResponse)
async def verify_face(request: VerifyRequest):
    """
    Compare an incoming face image against all enrolled BioStar2 users.

    Body:
      - image_base64: str  — JPEG/PNG image encoded as base64

    Returns:
      - matched: bool
      - user_id: str | None
      - user_name: str | None
      - confidence: float | None  (cosine similarity 0.0–1.0)
    """
    if cache.size() == 0:
        raise HTTPException(status_code=503, detail="Embedding cache is empty — check BioStar2 connection.")

    result = matcher.verify(request.image_base64)
    return JSONResponse(content=result)


@app.get("/cache/status")
async def cache_status():
    """Returns how many faces are currently cached."""
    return {"enrolled_faces": cache.size(), "users": cache.list_users()}


@app.post("/cache/refresh")
async def refresh_cache():
    """Manually trigger a cache refresh from BioStar2."""
    before = cache.size()
    await cache.refresh()
    after = cache.size()
    return {"status": "refreshed", "before": before, "after": after}
