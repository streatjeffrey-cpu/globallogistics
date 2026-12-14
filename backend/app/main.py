
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import models
from .config import settings
from .database import SessionLocal, engine
from .routers import admin, auth, tracking, ws
from .security import hash_password


@asynccontextmanager
async def lifespan(_: FastAPI):
    models.Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        if db.query(models.User.id).first() is None:
            db.add(
                models.User(
                    email=settings.admin_email.strip().lower(),
                    password_hash=hash_password(settings.admin_password),
                    role=models.Role.superadmin,
                )
            )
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
