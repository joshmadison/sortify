from __future__ import annotations

from contextlib import asynccontextmanager
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import config
from .database import init_db
from .routers import documents, jobs, settings
from .services.paperless_push import release_stuck_pushes


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    # A restart cuts off running pushes; never leave them stuck in "pushing".
    release_stuck_pushes()
    yield


app = FastAPI(
    title="Sortify",
    version="0.1.0",
    description="Split a scanned PDF into individual documents: suggestions, review, ZIP export and an optional Paperless-ngx bridge.",
    lifespan=lifespan,
)

UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


@app.middleware("http")
async def guard_requests(request: Request, call_next):
    """Cheap protections for an app without login that runs on localhost.

    - Reject state-changing requests sent by other websites (CSRF): browsers
      mark them with Sec-Fetch-Site or an Origin that differs from the host.
    - Reject uploads that announce a body larger than the limit before
      anything is written to disk.
    """
    if request.method in UNSAFE_METHODS:
        host = request.headers.get("host", "")
        origin = request.headers.get("origin")
        allowed_origin = origin in config.CORS_ORIGINS
        if not allowed_origin and (
            request.headers.get("sec-fetch-site") == "cross-site"
            or (origin and urlsplit(origin).netloc != host)
        ):
            return JSONResponse({"detail": "Cross-site request blocked."}, status_code=403)
        length = request.headers.get("content-length")
        if length and length.isdigit() and int(length) > config.MAX_UPLOAD_BYTES + 1024 * 1024:
            limit = config.MAX_UPLOAD_BYTES // (1024 * 1024)
            return JSONResponse({"detail": f"PDF is larger than {limit} MB."}, status_code=413)
    return await call_next(request)


app.add_middleware(TrustedHostMiddleware, allowed_hosts=config.ALLOWED_HOSTS)

if config.CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.CORS_ORIGINS,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

app.include_router(jobs.router)
app.include_router(documents.router)
app.include_router(settings.router)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "sortify"}


class SPAStaticFiles(StaticFiles):
    """Serve the built frontend and fall back to index.html for client routes.

    The React app uses browser routing (/jobs/<id>, /settings, /info), so a
    reload on such a URL must return the app shell instead of a 404. Unknown
    API paths still answer with a real 404.
    """

    async def get_response(self, path: str, scope):
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            if exc.status_code != 404 or path.startswith("api"):
                raise
            return await super().get_response("index.html", scope)


if config.FRONTEND_DIST.exists():
    app.mount(
        "/",
        SPAStaticFiles(directory=config.FRONTEND_DIST, html=True),
        name="frontend",
    )
