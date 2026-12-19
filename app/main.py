import json
import logging
import os
import time
from collections import defaultdict, deque
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from . import account, reflection, social
from .core import engine, prod

app = FastAPI(
    title="SoulChat Next",
    version="2.0",
    redoc_url=None,
    docs_url=None if prod else "/docs",
)
static = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=static))
for router in (account.router, reflection.router, social.router):
    app.include_router(router)


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(static / "index.html")


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/ready")
def ready():
    try:
        with engine.connect() as conn:
            if conn.scalar(text("select version_num from alembic_version")) == "001":
                conn.execute(text("select id from users limit 1"))
                return health()
    except SQLAlchemyError:
        pass
    return error(503, "Database unavailable or migration pending")


def error(code, detail):
    return JSONResponse({"detail": detail}, status_code=code)


@app.exception_handler(IntegrityError)
async def conflict(request, exc):
    return error(409, "This entry already exists or is unavailable")


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return error(422, "Please check the form values and lengths")


limits = defaultdict(deque)


def throttle(request):
    path = request.url.path.rstrip("/")
    if not path.startswith("/api/") or path in ("/api/health", "/api/ready"):
        return False
    auth = path in ("/api/login", "/api/register", "/api/recover")
    read = request.method == "GET"
    key = (request.client.host if request.client else "-", auth, read)
    t = time.monotonic()
    if len(limits) > 5000:
        for k in list(limits):
            if limits[k][-1] < t - 60:
                del limits[k]
    bucket = limits[key]
    while bucket and bucket[0] < t - 60:
        bucket.popleft()
    if len(bucket) >= (12 if auth else 180 if read else 50):
        return True
    bucket.append(t)
    return False


@app.middleware("http")
async def protect(request: Request, call_next):
    origin = request.headers.get("origin")
    expected = os.getenv("ORIGIN") or str(request.base_url).rstrip("/")
    if throttle(request):
        response = error(429, "Too many requests. Try again in a minute.")
    elif request.method not in ("GET", "HEAD", "OPTIONS") and (
        (origin and origin != expected) or request.headers.get("x-soul") != "1"
    ):
        response = error(403, "Invalid request origin or header")
    elif (
        "transfer-encoding" in request.headers
        or not request.headers.get("content-length", "0").isdigit()
        or int(request.headers.get("content-length", "0")) > 64000
    ):
        response = error(413, "Request too large")
    else:
        try:
            response = await call_next(request)
        except Exception:
            response = error(500, "Unable to complete the request")
    response.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Referrer-Policy": "no-referrer",
            "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
        }
    )
    if request.url.path != "/docs" or prod:
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
        )
    if prod:
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
    logging.getLogger("uvicorn.error").info(
        json.dumps(
            dict(
                method=request.method,
                status=response.status_code,
                route=getattr(request.scope.get("route"), "path", "static"),
            )
        )
    )
    return response
