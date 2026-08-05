# main.py
# Main FastAPI application — all routes defined here
# Run: python main.py   (or)   uvicorn main:app --reload

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from typing import List
import os
import psycopg2

from database import get_db, init_db
from models import LoginRequest, UserCreate, UserUpdate, UserResponse, TokenResponse
from schemas import StatsResponse, MessageResponse
from auth import (
    hash_password, verify_password,
    create_token,
    get_current_user, require_admin
)

# ── App Setup ─────────────────────────────────────────────────────────────────
app = FastAPI(
    title="Nexus API",
    description="Full-stack Auth + CRUD API with Role-Based Access Control",
    version="2.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ✅ VERY IMPORTANT — initialize DB + create default admin (runs once, on startup)
init_db()

# ── Serve Frontend Static Files ───────────────────────────────────────────────
FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

@app.get("/app/{page}", include_in_schema=False)
def serve_page(page: str):
    filepath = os.path.join(FRONTEND_DIR, page)
    if not os.path.isfile(filepath):
        raise HTTPException(status_code=404, detail="Page not found")
    return FileResponse(filepath)

@app.get("/app", include_in_schema=False)
def serve_index():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))

# ── Root ──────────────────────────────────────────────────────────────────────
@app.get("/")
def root():
    return {
        "message": "Nexus API is running ✅",
        "docs": "Visit /docs for Swagger UI",
        "default_admin": "username=admin | password=admin123"
    }

# ── Helper: convert RealDictRow to plain dict ─────────────────────────────────
def row_to_dict(row):
    return dict(row) if row else None

# ══════════════════════════════════════════════════════════════════════════════
#  AUTH ROUTES — Public (no token needed)
# ══════════════════════════════════════════════════════════════════════════════

@app.post("/login", summary="Login for both admin and user")
def login(req: LoginRequest):
    conn = get_db()
    cur  = conn.cursor()
    try:
        username = req.username.strip()
        cur.execute("SELECT * FROM users WHERE username = %s", (username,))
        user = cur.fetchone()

        if not user:
            raise HTTPException(status_code=401, detail="Invalid username or password")
        if not verify_password(req.password, user["password"]):
            raise HTTPException(status_code=401, detail="Invalid password for this username")

        token = create_token(user["id"], user["username"], user["role"])
        return {
            "message": "Login successful",
            "token": token,
            "user": {
                "id":       user["id"],
                "username": user["username"],
                "email":    user["email"],
                "role":     user["role"]
            }
        }
    finally:
        cur.close()
        conn.close()

@app.post("/register", status_code=201, summary="Register a new user account")
def register(req: UserCreate):
    conn = get_db()
    cur  = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO users (username, email, password, role) VALUES (%s, %s, %s, 'user') RETURNING *",
            (req.username, req.email, hash_password(req.password))
        )
        user  = cur.fetchone()
        conn.commit()
        token = create_token(user["id"], user["username"], user["role"])
        return {
            "message": "Account created successfully",
            "token": token,
            "user": {"id": user["id"], "username": user["username"], "email": user["email"], "role": user["role"]}
        }
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        raise HTTPException(status_code=400, detail="Username or email already exists")
    finally:
        cur.close()
        conn.close()

# ══════════════════════════════════════════════════════════════════════════════
#  USER ROUTES — Any logged-in user (token required)
# ══════════════════════════════════════════════════════════════════════════════

@app.get("/me", summary="Get my own profile")
def get_me(current = Depends(get_current_user)):
    conn = get_db()
    cur  = conn.cursor()
    cur.execute("SELECT id, username, email, role FROM users WHERE id = %s", (current["sub"],))
    user = cur.fetchone()
    cur.close()
    conn.close()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {"id": user["id"], "username": user["username"], "email": user["email"], "role": user["role"]}

@app.put("/me", summary="Update my own profile")
def update_me(req: UserUpdate = None, current = Depends(get_current_user)):
    if req is None:
        raise HTTPException(status_code=400, detail="No data provided")

    conn = get_db()
    cur  = conn.cursor()
    try:
        fields, values = [], []
        if req.username is not None:
            fields.append("username = %s"); values.append(req.username)
        if req.email is not None:
            fields.append("email = %s");    values.append(req.email)
        if req.password is not None:
            fields.append("password = %s"); values.append(hash_password(req.password))

        if not fields:
            raise HTTPException(status_code=400, detail="No fields to update")

        values.append(current["sub"])
        cur.execute(f"UPDATE users SET {', '.join(fields)} WHERE id = %s", values)
        conn.commit()

        cur.execute("SELECT id, username, email, role FROM users WHERE id = %s", (current["sub"],))
        user = cur.fetchone()
        return {"message": "Profile updated", "user": {"id": user["id"], "username": user["username"], "email": user["email"], "role": user["role"]}}
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        raise HTTPException(status_code=400, detail="Username or email already taken")
    finally:
        cur.close()
        conn.close()

@app.delete("/me", summary="Delete my own account")
def delete_me(current = Depends(get_current_user)):
    conn = get_db()
    cur  = conn.cursor()
    cur.execute("SELECT * FROM users WHERE id = %s", (current["sub"],))
    user = cur.fetchone()
    if not user:
        cur.close(); conn.close()
        raise HTTPException(status_code=404, detail="User not found")
    if user["username"] == "admin":
        cur.close(); conn.close()
        raise HTTPException(status_code=400, detail="Cannot delete the main admin account")
    cur.execute("DELETE FROM users WHERE id = %s", (current["sub"],))
    conn.commit()
    cur.close()
    conn.close()
    return {"message": "Your account has been deleted successfully"}

# ══════════════════════════════════════════════════════════════════════════════
#  ADMIN ROUTES — Admin only (require_admin dependency)
# ══════════════════════════════════════════════════════════════════════════════

@app.get("/admin/stats", response_model=StatsResponse, summary="Get dashboard statistics")
def admin_stats(admin = Depends(require_admin)):
    conn = get_db()
    cur  = conn.cursor()
    cur.execute("SELECT COUNT(*) AS cnt FROM users")
    total = cur.fetchone()["cnt"]
    cur.execute("SELECT COUNT(*) AS cnt FROM users WHERE role = 'admin'")
    admins = cur.fetchone()["cnt"]
    cur.execute("SELECT COUNT(*) AS cnt FROM users WHERE role = 'user'")
    users  = cur.fetchone()["cnt"]
    cur.close()
    conn.close()
    return {"total_users": total, "admin_count": admins, "user_count": users}

@app.get("/admin/users", summary="Get all users")
def admin_get_all_users(admin = Depends(require_admin)):
    conn = get_db()
    cur  = conn.cursor()
    cur.execute("SELECT id, username, email, role FROM users")
    users = cur.fetchall()
    cur.close()
    conn.close()
    return {
        "users": [{"id": u["id"], "username": u["username"], "email": u["email"], "role": u["role"]} for u in users],
        "total": len(users)
    }

@app.get("/admin/users-only", summary="Get regular users only")
def admin_get_regular_users(admin = Depends(require_admin)):
    conn = get_db()
    cur  = conn.cursor()
    cur.execute("SELECT id, username, email, role FROM users WHERE role = 'user'")
    users = cur.fetchall()
    cur.close()
    conn.close()
    return {
        "users": [{"id": u["id"], "username": u["username"], "email": u["email"], "role": u["role"]} for u in users],
        "total": len(users)
    }

@app.get("/admin/admins-only", summary="Get admin users only")
def admin_get_admins(admin = Depends(require_admin)):
    conn = get_db()
    cur  = conn.cursor()
    cur.execute("SELECT id, username, email, role FROM users WHERE role = 'admin'")
    users = cur.fetchall()
    cur.close()
    conn.close()
    return {
        "users": [{"id": u["id"], "username": u["username"], "email": u["email"], "role": u["role"]} for u in users],
        "total": len(users)
    }

@app.get("/admin/users/{user_id}", summary="Get single user by ID")
def admin_get_user(user_id: int, admin = Depends(require_admin)):
    conn = get_db()
    cur  = conn.cursor()
    cur.execute("SELECT id, username, email, role FROM users WHERE id = %s", (user_id,))
    user = cur.fetchone()
    cur.close()
    conn.close()
    if not user:
        raise HTTPException(status_code=404, detail=f"User #{user_id} not found")
    return {"id": user["id"], "username": user["username"], "email": user["email"], "role": user["role"]}

@app.post("/admin/users", status_code=201, summary="Create a new user")
def admin_create_user(req: UserCreate, admin = Depends(require_admin)):
    conn = get_db()
    cur  = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO users (username, email, password, role) VALUES (%s, %s, %s, %s) RETURNING *",
            (req.username, req.email, hash_password(req.password), req.role)
        )
        user = cur.fetchone()
        conn.commit()
        role_label = "Admin" if user["role"] == "admin" else "User"
        return {
            "message": f"{role_label} '{req.username}' created successfully",
            "user": {"id": user["id"], "username": user["username"], "email": user["email"], "role": user["role"]}
        }
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        raise HTTPException(status_code=400, detail="Username or email already exists")
    finally:
        cur.close()
        conn.close()

@app.put("/admin/users/{user_id}", summary="Update any user")
def admin_update_user(user_id: int, req: UserUpdate = None, admin = Depends(require_admin)):
    if req is None:
        raise HTTPException(status_code=400, detail="No data provided")

    conn = get_db()
    cur  = conn.cursor()
    try:
        cur.execute("SELECT * FROM users WHERE id = %s", (user_id,))
        user = cur.fetchone()
        if not user:
            raise HTTPException(status_code=404, detail=f"User #{user_id} not found")

        fields, values = [], []
        if req.username is not None:
            fields.append("username = %s"); values.append(req.username)
        if req.email is not None:
            fields.append("email = %s");    values.append(req.email)
        if req.password is not None:
            fields.append("password = %s"); values.append(hash_password(req.password))
        if req.role is not None:
            if req.role not in ("user", "admin"):
                raise HTTPException(status_code=400, detail="Role must be 'user' or 'admin'")
            fields.append("role = %s");     values.append(req.role)

        if not fields:
            raise HTTPException(status_code=400, detail="No fields to update")

        values.append(user_id)
        cur.execute(f"UPDATE users SET {', '.join(fields)} WHERE id = %s", values)
        conn.commit()

        cur.execute("SELECT id, username, email, role FROM users WHERE id = %s", (user_id,))
        updated = cur.fetchone()
        return {
            "message": "User updated successfully",
            "user": {"id": updated["id"], "username": updated["username"], "email": updated["email"], "role": updated["role"]}
        }
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        raise HTTPException(status_code=400, detail="Username or email already taken")
    finally:
        cur.close()
        conn.close()

@app.delete("/admin/users/{user_id}", summary="Delete a user")
def admin_delete_user(user_id: int, admin = Depends(require_admin)):
    conn = get_db()
    cur  = conn.cursor()
    cur.execute("SELECT * FROM users WHERE id = %s", (user_id,))
    user = cur.fetchone()
    if not user:
        cur.close(); conn.close()
        raise HTTPException(status_code=404, detail=f"User #{user_id} not found")
    if user["username"] == "admin":
        cur.close(); conn.close()
        raise HTTPException(status_code=400, detail="Cannot delete the main admin account")
    cur.execute("DELETE FROM users WHERE id = %s", (user_id,))
    conn.commit()
    cur.close()
    conn.close()
    return {"message": f"User #{user_id} deleted successfully"}

# ══════════════════════════════════════════════════════════════════════════════
#  START SERVER — this is what was missing before.
#  Running "python main.py" now actually starts Uvicorn on port 8000.
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
