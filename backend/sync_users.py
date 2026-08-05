import json
from pathlib import Path

import psycopg2
import psycopg2.extras

from database import DB_CONFIG


def main():
    conn = psycopg2.connect(**DB_CONFIG, cursor_factory=psycopg2.extras.RealDictCursor)
    cur = conn.cursor()
    try:
        cur.execute("SELECT id, username, email, role FROM users ORDER BY id")
        rows = cur.fetchall()
        payload = [dict(row) for row in rows]

        out_file = Path(__file__).with_name("current_users.json")
        out_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(f"Exported {len(payload)} users to {out_file}")
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    main()
