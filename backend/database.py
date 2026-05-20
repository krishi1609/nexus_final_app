# database.py

import psycopg2
import psycopg2.extras
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# 🔹 Database URL (change password if needed)
DATABASE_URL = "postgresql://postgres:123456@localhost:5432/nexus_db"

# 🔹 SQLAlchemy setup
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 🔹 Connection config
DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "dbname": "nexus_db",
    "user": "postgres",
    "password": "123456",
}

# ✅ Get DB connection
def get_db():
    conn = psycopg2.connect(
        **DB_CONFIG,
        cursor_factory=psycopg2.extras.RealDictCursor
    )
    return conn

# ✅ Initialize DB + Create Admin (HASHED PASSWORD)
def init_db():
    conn = get_db()
    cur = conn.cursor()

    # 🔹 Create table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            username VARCHAR(100) UNIQUE NOT NULL,
            email VARCHAR(255) UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role VARCHAR(20) DEFAULT 'user'
        )
    """)
    conn.commit()

    # 🔹 Check if admin exists
    cur.execute("SELECT * FROM users WHERE username = 'admin'")
    user = cur.fetchone()

    # 🔥 Create admin with HASHED password
    if not user:
        from auth import hash_password

        cur.execute("""
            INSERT INTO users (username, email, password, role)
            VALUES (%s, %s, %s, %s)
        """, (
            "admin",
            "admin@nexus.com",
            hash_password("admin123"),  # ✅ FIXED (hashed password)
            "admin"
        ))
        conn.commit()
        print("✅ Admin created: admin / admin123")

    cur.close()
    conn.close()

    print("✅ Database Ready")