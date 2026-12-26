import json
import logging
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from app import chat, documents
from app.config import ROOT, settings
from app.database import prepare_database
from app.embeddings import embed
from app.processing import resume_unfinished

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)
WEBSITE = ROOT / "frontend" / "dist"


def _warm_up() -> None:
    try:
        embed(["warm up"])  # load the model now so the first question isn't slow
        resume_unfinished()
    except Exception:
        logging.getLogger("intellidocs").exception("Start-up work failed")


@asynccontextmanager
async def lifespan(_: FastAPI):
    prepare_database()
    threading.Thread(target=_warm_up, daemon=True).start()
    yield


app = FastAPI(title="IntelliDocs API", version="2.0.0", lifespan=lifespan,
              docs_url="/api/docs", openapi_url="/api/openapi.json", redoc_url=None)
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(
    CORSMiddleware, allow_origins=[o.strip() for o in settings.allowed_origins.split(",") if o.strip()],
    allow_methods=["GET", "POST", "DELETE"], allow_headers=["Authorization", "Content-Type"],
)
app.include_router(documents.router)
app.include_router(chat.router)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    if not request.url.path.startswith("/api/docs"):
        response.headers["Content-Security-Policy"] = (
            f"default-src 'self'; connect-src 'self' {settings.supabase_url}; img-src 'self' data:; font-src 'self' data:; "
            "style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
        )
    return response


@app.exception_handler(RequestValidationError)
async def invalid_request(_: Request, error: RequestValidationError):
    first = error.errors()[0]
    if "question" in first["loc"]:
        return JSONResponse({"detail": "Questions can be up to 2,000 characters."}, 422)
    return JSONResponse({"detail": "That request wasn't valid."}, 422)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/config.js", include_in_schema=False)
def website_config():
    """Public settings for the website. The publishable key is meant to be seen by browsers."""
    values = {"supabaseUrl": settings.supabase_url, "supabaseKey": settings.supabase_publishable_key,
              "guestLogin": settings.guest_login}
    return Response(f"window.INTELLIDOCS = {json.dumps(values)};", media_type="text/javascript",
                    headers={"Cache-Control": "no-cache"})


@app.api_route("/api/{path:path}", methods=["GET", "POST", "PUT", "DELETE"], include_in_schema=False)
def unknown_api(path: str):
    raise HTTPException(404, "Not found")


if WEBSITE.exists():
    app.mount("/assets", StaticFiles(directory=WEBSITE / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def website(path: str):
        file = (WEBSITE / path).resolve()
        if path and file.is_relative_to(WEBSITE) and file.is_file():
            return FileResponse(file)
        return FileResponse(WEBSITE / "index.html", headers={"Cache-Control": "no-cache"})
