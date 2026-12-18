from typing import Literal

import jwt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

from app.database.db import get_connection
from app.services.auth_service import (
    create_access_token,
    decode_token,
    hash_password,
    to_public_user,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])
bearer = HTTPBearer()


class RegisterIn(BaseModel):
    full_name: str
    email: str
    password: str
    # Public registration accepts only these two roles. Admin is never accepted.
    role: Literal["caregiver", "patient"]


class LoginIn(BaseModel):
    email: str
    password: str


@router.post("/register", status_code=201)
def register(data: RegisterIn):
    email = data.email.strip().lower()

    if len(data.password) < 8:
        raise HTTPException(400, "Password must be at least 8 characters.")

    conn = get_connection()
    try:
        exists = conn.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone()
        if exists:
            raise HTTPException(409, "An account with this email already exists.")

        cur = conn.execute(
            "INSERT INTO users (full_name, email, password_hash, role) VALUES (?, ?, ?, ?)",
            (data.full_name.strip(), email, hash_password(data.password), data.role),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM users WHERE id = ?", (cur.lastrowid,)).fetchone()
        return to_public_user(row)
    finally:
        conn.close()


@router.post("/login")
def login(data: LoginIn):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM users WHERE email = ?", (data.email.strip().lower(),)
        ).fetchone()
    finally:
        conn.close()

    if not row or not verify_password(data.password, row["password_hash"]):
        raise HTTPException(401, "Invalid email or password.")

    # The role comes from the database row, not from the request
    token = create_access_token(row["id"], row["role"])
    return {"token": token, "user": to_public_user(row)}


def get_current_user(creds: HTTPAuthorizationCredentials = Depends(bearer)) -> dict:
    try:
        payload = decode_token(creds.credentials)
    except jwt.PyJWTError:
        raise HTTPException(401, "Session expired. Please log in again.")

    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (int(payload["sub"]),)).fetchone()
    finally:
        conn.close()

    if not row:
        raise HTTPException(401, "Account not found.")
    return to_public_user(row)


def require_role(*allowed_roles: str):
    """Use as Depends(require_role('admin')) to lock a route to certain roles."""
    def checker(user: dict = Depends(get_current_user)) -> dict:
        if user["role"] not in allowed_roles:
            raise HTTPException(403, "You do not have access to this page.")
        return user
    return checker


@router.get("/me")
def me(user: dict = Depends(get_current_user)):
    return user