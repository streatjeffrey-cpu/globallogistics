
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .routers import admin, auth, tracking, ws


app = FastAPI(
    title="GlobalLogistics API",
    description="GlobalLogistics shipment management and tracking API",
    version="1.0.0",
)


# CORS CONFIGURATION
allowed_origins = [
    origin.strip()
    for origin in settings.cors_origins.split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# API ROUTERS
app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(tracking.router)
app.include_router(ws.router)


# HOME ENDPOINT
@app.get("/")
async def home():
    return {
        "status": "Server is running",
        "application": "GlobalLogistics",
        "version": "1.0.0",
    }
