# models.py
# Pydantic models for request/response validation

from pydantic import BaseModel, EmailStr
from typing import Optional

# ── Request Models (what client sends) ───────────────────────────────────────

class LoginRequest(BaseModel):
    """Used for login endpoint"""
    username: str
    password: str

class UserCreate(BaseModel):
    """Used by admin to create a new user"""
    username: str
    email:    str
    password: str
    role:     str = "user"  # default role is 'user'

class UserUpdate(BaseModel):
    """Used to update a user's profile (all fields optional)"""
    username: Optional[str] = None
    email:    Optional[str] = None
    password: Optional[str] = None
    role:     Optional[str] = None  # only honoured by admin routes
    model_config = {"extra": "ignore"}

# ── Response Models (what server returns) ────────────────────────────────────

class UserResponse(BaseModel):
    """Safe user response — never exposes password"""
    id:       int
    username: str
    email:    str
    role:     str

class TokenResponse(BaseModel):
    """JWT token response after successful login"""
    token:   str
    user:    UserResponse
    message: str
