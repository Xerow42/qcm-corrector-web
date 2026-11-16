from pathlib import Path
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from security import current_identity, verify_token
from fastapi.middleware.cors import CORSMiddleware
from api.routes import router as scan_router

app = FastAPI(title="QCM Scanner API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in __import__("os").getenv("CORS_ORIGINS", "http://localhost:3000").split(",") if origin.strip()],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
@app.middleware("http")
async def authenticate_request(request: Request, call_next):
    raw = request.headers.get("Authorization", "")
    identity = None
    if raw.lower().startswith("bearer "):
        try:
            identity = verify_token(raw.split(" ", 1)[1])
        except HTTPException as exc:
            return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})

    path = request.url.path

    requires_auth = (
        path.startswith("/api/admin/")
        or (
            request.method == "GET"
            and (
                path == "/api/sessions"
                or path.startswith("/api/sessions/")
                or path.startswith("/api/qcms/")
            )
        )
    )

    if requires_auth and identity is None:
        return JSONResponse(
            status_code=401,
            content={"detail": "Authentication required"},
        )

    ctx_token = current_identity.set(identity)
    try:
        return await call_next(request)
    finally:
        current_identity.reset(ctx_token)

app.include_router(scan_router)

@app.get("/")
def root() -> dict:
    return {
        "service": "qcm-scanner",
        "status": "running",
        "docs": "/docs",
        "db_health": "/api/health/db",
        "web": "http://localhost:3000",
        "sample_image_expected_at": str(Path("backend/data/samples/qcm_format_example.jpg")),
    }
