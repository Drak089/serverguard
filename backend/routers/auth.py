"""
Dashboard login endpoint.
POST /api/v1/auth/login  – returns a JWT for dashboard access.
"""
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from auth import authenticate_admin, create_access_token

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


class LoginRequest(BaseModel):
    username: str
    password: str


@router.post("/login")
def login(body: LoginRequest):
    if not authenticate_admin(body.username, body.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )
    token = create_access_token({"sub": body.username})
    return {"access_token": token, "token_type": "bearer"}
