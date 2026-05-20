# auth.py
# Handles JWT token creation/verification, password hashing, and route guards

import hashlib
import datetime
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt  # PyJWT

# ── Config ────────────────────────────────────────────────────────────────────
SECRET_KEY = "nexus_super_secret_key_2024"
ALGORITHM  = "HS256"
TOKEN_EXPIRE_HOURS = 24

security = HTTPBearer()  # extracts Bearer token from Authorization header

# ── Password Hashing ──────────────────────────────────────────────────────────

def hash_password(password: str) -> str:
    """Hash password using SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(plain: str, hashed: str) -> bool:
    """Compare plain password against stored hash"""
    return hash_password(plain) == hashed

# ── JWT Token ─────────────────────────────────────────────────────────────────

def create_token(user_id: int, username: str, role: str) -> str:
    """Create a signed JWT token with user info and expiry"""
    payload = {
        "sub":      str(user_id),   # subject = user ID
        "username": username,
        "role":     role,
        "exp":      datetime.datetime.utcnow() + datetime.timedelta(hours=TOKEN_EXPIRE_HOURS)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def decode_token(token: str) -> dict:
    """Decode and verify a JWT token, raise 401 if invalid"""
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired. Please login again.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token. Please login again.")

# ── Route Dependencies (Dependency Injection) ─────────────────────────────────

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """Dependency: verifies token, returns payload. Any logged-in user passes."""
    return decode_token(credentials.credentials)

def require_admin(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """Dependency: verifies token AND checks role == 'admin'. Blocks regular users."""
    payload = decode_token(credentials.credentials)
    if payload.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Access denied. Admin privileges required.")
    return payload
