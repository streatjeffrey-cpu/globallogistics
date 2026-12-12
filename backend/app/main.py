from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi.errors import RateLimitExceeded
from slowapi import _rate_limit_exceeded_handler

from .config import settings
from .database import Base, SessionLocal, engine
from .models import Role, User
from .ratelimit import limiter
from .routers import admin, auth, tracking
from .routers import ws as ws_router
from .security import hash_password

app = FastAPI(title="GlobalLogistics LTD API")

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def seed_admin() -> None:
    with SessionLocal() as db:
        exists = db.query(User).filter(
            User.email == settings.admin_email.lower()
        ).first()
        if not exists:
            db.add(User(
                email=settings.admin_email.lower(),
                password_hash=hash_password(settings.admin_password),
                role=Role.superadmin,
            ))
            db.commit()


@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    seed_admin()


app.include_router(auth.router)
app.include_router(tracking.router)
app.include_router(admin.router)
app.include_router(ws_router.router)
