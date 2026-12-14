
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from . import models
from .config import settings
from .database import SessionLocal, engine
from .routers import admin, auth, tracking, ws
from .security import hash_password


@asynccontextmanager
async def lifespan(_: FastAPI):
    models.Base.metadata.create_all(bind=engine)
    if engine.dialect.name == "postgresql":
        with engine.begin() as connection:
            connection.execute(
                text("ALTER TYPE shipment_status ADD VALUE IF NOT EXISTS 'hold'")
            )
    with SessionLocal() as db:
        admin_email = settings.admin_email.strip().lower()
        admin = (
            db.query(models.User)
            .filter(models.User.email == admin_email)
            .first()
        )
        if admin is None:
            admin = models.User(email=admin_email)
            db.add(admin)
        # Render's configured owner credentials are authoritative for secure resets.
        admin.password_hash = hash_password(settings.admin_password)
        admin.role = models.Role.superadmin
        admin.is_active = True
        db.commit()
    yield


app = FastAPI(
    title="GlobalLogistics API",
    description="GlobalLogistics shipment management and tracking API",
    version="1.0.0",
    lifespan=lifespan,
)

allowed_origins = [
    origin.strip()
    for origin in settings.cors_origins.split(",")
    if origin.strip()
]
live_frontend_origin = "https://globallogistics-3.onrender.com"
if live_frontend_origin not in allowed_origins:
    allowed_origins.append(live_frontend_origin)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(tracking.router)
app.include_router(ws.router)


@app.get("/")
async def home():
    return {
        "status": "Server is running",
        "application": "GlobalLogistics",
        "version": "1.0.0",
    }
