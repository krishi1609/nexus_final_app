# schemas.py
# Additional response schemas and helpers for clean API responses

from pydantic import BaseModel
from typing import List

class StatsResponse(BaseModel):
    """Dashboard statistics"""
    total_users:  int
    admin_count:  int
    user_count:   int

class MessageResponse(BaseModel):
    """Generic message response"""
    message: str

class UsersListResponse(BaseModel):
    """List of users"""
    users: list
    total: int
