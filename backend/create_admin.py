import getpass
import sqlite3

from app.database.db import get_connection, init_db
from app.services.auth_service import hash_password


def main():
    init_db()

    full_name = input("Admin full name: ").strip()
    email = input("Admin email: ").strip().lower()
    password = getpass.getpass("Admin password (min 8 characters): ")

    if len(password) < 8:
        print("Password must be at least 8 characters.")
        return

    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO users (full_name, email, password_hash, role) VALUES (?, ?, ?, 'admin')",
            (full_name, email, hash_password(password)),
        )
        conn.commit()
        print("Admin account created.")
    except sqlite3.IntegrityError:
        print("An account with this email already exists.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()