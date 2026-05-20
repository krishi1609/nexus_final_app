# Nexus App

Full-stack user management system with JWT auth and role-based access control.

---

## ⚡ Quick Start

### 1. Install dependencies
```bash
cd backend
pip install -r requirements.txt
```

### 2. Run the server
```bash
cd backend
uvicorn main:app --reload
```

### 3. Open the app
```
http://127.0.0.1:8000/app/index.html
```

> ⚠️ Do NOT open HTML files directly from Windows Explorer / file system.
> Always access the app through http://127.0.0.1:8000

---

## 🔑 Default Credentials

| Role  | Username | Password  |
|-------|----------|-----------|
| Admin | admin    | admin123  |

---

## 📋 All API Routes

### Public
| Method | Route     | Description           |
|--------|-----------|-----------------------|
| POST   | /login    | Login (admin or user) |
| POST   | /register | Register new user     |

### User (token required)
| Method | Route | Description        |
|--------|-------|--------------------|
| GET    | /me   | View own profile   |
| PUT    | /me   | Update own profile |
| DELETE | /me   | Delete own account |

### Admin (admin token required)
| Method | Route             | Description          |
|--------|-------------------|----------------------|
| GET    | /admin/stats      | Dashboard statistics |
| GET    | /admin/users      | List all users       |
| GET    | /admin/users/{id} | Get user by ID       |
| POST   | /admin/users      | Create user          |
| PUT    | /admin/users/{id} | Update user + role   |
| DELETE | /admin/users/{id} | Delete user          |

### Interactive Docs
```
http://127.0.0.1:8000/docs
```
# nexus_final_app
