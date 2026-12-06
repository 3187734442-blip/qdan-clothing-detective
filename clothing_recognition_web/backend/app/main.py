from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from . import models  # noqa: F401
from .config import APP_NAME, CORS_ORIGINS, MEDIA_DIR, SESSION_MAX_AGE, SESSION_SECRET_KEY, UPLOAD_DIR
from .database import Base, SessionLocal, engine, ensure_schema
from .routers import admin, auth, outfit, predict, records, wardrobe
from .seed import seed_users
from .services.model_service import model_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    ensure_schema()
    with SessionLocal() as db:
        seed_users(db)
    model_service.initialize()
    yield


UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
app = FastAPI(title=APP_NAME, version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET_KEY,
    session_cookie="yipin_session",
    max_age=SESSION_MAX_AGE,
    same_site="lax",
    https_only=False,
)

app.include_router(auth.router)
app.include_router(predict.router)
app.include_router(records.router)
app.include_router(outfit.router)
app.include_router(wardrobe.router)
app.include_router(admin.router)
app.mount("/media", StaticFiles(directory=MEDIA_DIR), name="media")


@app.get("/api/health")
def health():
    return {"name": APP_NAME, "status": "ok", "model_ready": model_service.ready}
