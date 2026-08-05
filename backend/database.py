# database.py

import json
from pathlib import Path

import psycopg2
import psycopg2.extras
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Database URL
DATABASE_URL = "postgresql://postgres:newpassword123@localhost:5432/nexus_db"

# SQLAlchemy setup
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Connection config
DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "dbname": "nexus_db",
    "user": "postgres",
    "password": "newpassword123",
}


def get_db():
    conn = psycopg2.connect(
        **DB_CONFIG,
        cursor_factory=psycopg2.extras.RealDictCursor
    )
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()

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

    cur.execute("SELECT COUNT(*) AS cnt FROM users")
    row = cur.fetchone()
    user_count = row["cnt"] if row else 0

    if user_count == 0:
        seed_file = Path(__file__).with_name("current_users_seed.json")
        if seed_file.exists():
            seed_rows = json.loads(seed_file.read_text(encoding="utf-8"))
            for user in seed_rows:
                cur.execute(
                    """
                    INSERT INTO users (id, username, email, password, role)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (
                        user["id"],
                        user["username"],
                        user["email"],
                        user["password"],
                        user.get("role", "user"),
                    ),
                )
            conn.commit()

            cur.execute("""
                SELECT setval(
                    pg_get_serial_sequence('users', 'id'),
                    COALESCE((SELECT MAX(id) FROM users), 1),
                    true
                )
            """)
            conn.commit()
            print(f"Restored {len(seed_rows)} users from current_users_seed.json")
        else:
            from auth import hash_password

            cur.execute("""
                INSERT INTO users (username, email, password, role)
                VALUES (%s, %s, %s, %s)
            """, (
                "admin",
                "admin@nexus.com",
                hash_password("admin123"),
                "admin"
            ))
            conn.commit()
            print("Admin created: admin / admin123")

    cur.close()
    conn.close()
    print("Database Ready")
