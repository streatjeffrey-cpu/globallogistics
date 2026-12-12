from datetime import datetime, timedelta, timezone
import bcrypt

import jwt

from fastapi import Depends, HTTPException, status

from fastapi.security import OAuth2PasswordBearer

from sqlalchemy.orm import Session

from .config import settings

from .database import get_db

from .models import Role, User

def hash_password(password: str) -> str:

    password_bytes = password.encode("utf-8")

    hashed = bcrypt.hashpw(password_bytes, bcrypt.gensalt())

    return hashed.decode("utf-8")

def verify_password(password: str, hashed_password: str) -> bool:

    return bcrypt.checkpw(

        password.encode("utf-8"),

        hashed_password.encode("utf-8"),

    )

oauth2_scheme = OAuth2PasswordBearer(

    tokenUrl="/api/auth/login"

)

def create_access_token(user_id: int) -> str:

    expire = datetime.now(timezone.utc) + timedelta(

        minutes=settings.access_token_expire_minutes

    )

    payload = {

        "sub": str(user_id),

        "exp": expire,

    }

    return jwt.encode(

        payload,

        settings.secret_key,

        algorithm="HS256",

    )

def get_current_user(

    token: str = Depends(oauth2_scheme),

    db: Session = Depends(get_db),

) -> User:

    credentials_error = HTTPException(

        status_code=status.HTTP_401_UNAUTHORIZED,

        detail="Invalid or expired credentials",

        headers={"WWW-Authenticate": "Bearer"},

    )

    try:

        payload = jwt.decode(

            token,

            settings.secret_key,

            algorithms=["HS256"],

        )

        user_id = payload.get("sub")

        if not user_id:

            raise credentials_error

        user = db.get(User, int(user_id))

    except (jwt.InvalidTokenError, ValueError, TypeError):

        raise credentials_error

    if not user or not user.is_active:

        raise credentials_error

    return user

def require_role(required_role: Role):

    def role_checker(

        user: User = Depends(get_current_user),

    ) -> User:

        if user.role != required_role:

            raise HTTPException(

                status_code=status.HTTP_403_FORBIDDEN,

                detail="Access denied",

            )

        return user

    return role_checker
