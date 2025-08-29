from __future__ import annotations
import logging
from typing import Dict

from fastapi import FastAPI, Depends, Header, HTTPException
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from .config import settings
from .auth import verify_jwt
from .schemas import TextRequest, AnalyzeResponse, SentimentResult, SentimentScores, ModerationFlags, ModerationResult, Entity
from .model_loader import InferenceEngine
from .utils import new_request_id, now_ms, summarize_text, hash_text
from .cache import MemoryCache, RedisCache

# ---------- Logging ----------
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s - %(message)s",
)
logger = logging.getLogger("mlops_nlp")

# Optional: Azure Monitor / App Insights
try:
    if settings.APPLICATIONINSIGHTS_CONNECTION_STRING:
        from azure.monitor.opentelemetry import configure_azure_monitor
        configure_azure_monitor(connection_string=settings.APPLICATIONINSIGHTS_CONNECTION_STRING)
        logger.info("Azure Monitor configured.")
except Exception as e:  # pragma: no cover
    logger.warning("Azure Monitor setup failed: %s", e)

app = FastAPI(title=settings.APP_NAME, version="1.1.0")
limiter = Limiter(key_func=get_remote_address, default_limits=[settings.RATE_LIMIT])
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, lambda request, exc: JSONResponse({"detail": "Rate limit exceeded"}, status_code=429))
app.add_middleware(SlowAPIMiddleware)


# CORS for demo UI
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.CORS_ORIGINS),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Cache (Redis if enabled, otherwise in-memory)
try:
    if settings.ENABLE_REDIS:
        _cache = RedisCache(settings.REDIS_URL)
        logger.info("Using Redis cache at %s", settings.REDIS_URL)
    else:
        _cache = MemoryCache()
        logger.info("Using in-memory cache.")
except Exception as e:  # pragma: no cover
    logger.warning("Cache init failed, falling back to memory: %s", e)
    _cache = MemoryCache()

# ---------- Security (API Key) ----------
def verify_api_key(x_api_key: str | None = Header(default=None)):
    if settings.API_KEY and x_api_key != settings.API_KEY:
        raise HTTPException(status_code=401, detail="Invalid or missing API key.")
    return True

# ---------- Endpoints ----------
@app.get("/healthz")
def healthz() -> Dict[str, str]:
    return {"status": "ok"}

@app.post("/analyze", response_model=AnalyzeResponse)
@limiter.limit(settings.RATE_LIMIT)
async def analyze(req: TextRequest, _claims: dict = Depends(verify_jwt)):
    text = req.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Empty text.")
    if len(text) > settings.MAX_TEXT_LENGTH:
        raise HTTPException(status_code=413, detail=f"Text too long. Limit is {settings.MAX_TEXT_LENGTH} characters.")

    engine = InferenceEngine()
    cache_key = "analyze:" + hash_text(text) + ":" + hash_text(str(engine.versions))
    cached = await _cache.get(cache_key)
    if cached:
        cached["meta"]["cache"] = "hit"
        return AnalyzeResponse(**cached)

    rid = new_request_id()
    t0 = now_ms()

    # Run heavy inference in threadpool to avoid blocking event loop
    sentiment = await run_in_threadpool(engine.predict_sentiment, text)
    moderation = await run_in_threadpool(engine.predict_moderation, text)
    entities = await run_in_threadpool(engine.predict_ner, text)

    latency_ms = now_ms() - t0
    logger.info("RID=%s text='%s' label=%s latency_ms=%d",
                rid, summarize_text(text, 100), sentiment["label"], latency_ms)

    result = AnalyzeResponse(
        sentiment=SentimentResult(
            label=sentiment["label"],
            scores=SentimentScores(**sentiment["scores"]),
        ),
        moderation=ModerationResult(
            flags=ModerationFlags(**moderation["flags"]),
            raw=moderation["raw"],
        ),
        entities=[Entity(**e) for e in entities],
        meta={
            "request_id": rid,
            "latency_ms": latency_ms,
            "model_versions": engine.versions,
        }
    )

    try:
        await _cache.set(cache_key, result.model_dump(), settings.CACHE_TTL_SECONDS)
    except Exception as e:  # pragma: no cover
        logger.warning("Cache set failed: %s", e)

    return result

# Root convenience
@app.get("/")
def root():
    return JSONResponse({"message": f"Welcome to {settings.APP_NAME}. See /docs for Swagger UI."})
