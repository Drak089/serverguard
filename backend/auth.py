"""
Authentication helpers.

- Agents authenticate with a static Bearer token (stored in AgentToken table).
- Dashboard users authenticate with username/password → JWT.
"""
import os
import secrets
import time
from datetime import timedelta
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from database import get_db
from models import AgentToken

# ── JWT config ────────────────────────────────────────────────────────────────
SECRET_KEY  = os.environ.get("SERVERGUARD_SECRET", secrets.token_hex(32))
ALGORITHM   = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.environ.get("JWT_EXPIRE_MINUTES", 60 * 8))

# ── Password hashing ──────────────────────────────────────────────────────────
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# ── Admin credentials (env-based for MVP) ────────────────────────────────────
ADMIN_USER = os.environ.get("SERVERGUARD_ADMIN_USER", "admin")
ADMIN_PASS = os.environ.get("SERVERGUARD_ADMIN_PASS", "changeme")

bearer_scheme = HTTPBearer()


# ── Agent token auth ──────────────────────────────────────────────────────────

def verify_agent_token(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> AgentToken:
    token_record = (
        db.query(AgentToken)
        .filter(AgentToken.token == credentials.credentials, AgentToken.is_active == True)
        .first()
    )
    if not token_record:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or inactive agent token",
        )
    return token_record


# ── Dashboard (JWT) auth ──────────────────────────────────────────────────────

def create_access_token(data: dict) -> str:
    payload = data.copy()
    payload["exp"] = time.time() + ACCESS_TOKEN_EXPIRE_MINUTES * 60
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def verify_dashboard_token(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> str:
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        username: Optional[str] = payload.get("sub")
        if not username:
            raise ValueError
        return username
    except (JWTError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session",
        )


def authenticate_admin(username: str, password: str) -> bool:
    return username == ADMIN_USER and password == ADMIN_PASS


def generate_agent_token() -> str:
    return secrets.token_urlsafe(32)
