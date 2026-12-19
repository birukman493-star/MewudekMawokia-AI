import getpass

from app.database.db import get_connection, init_db
from app.services.auth_service import hash_password


def main():
    init_db()
    conn = get_connection()
    try:
        admins = conn.execute(
            "SELECT email FROM users WHERE role = 'admin'"
        ).fetchall()

        if not admins:
            print("No admin account found. Run create_admin.py instead.")
            return

        print("Admin accounts:")
        for admin in admins:
            print(f"  {admin['email']}")

        email = input("Email to reset: ").strip().lower()
        password = getpass.getpass("New password (min 8 characters): ")

        if len(password) < 8:
            print("Password must be at least 8 characters.")
            return

        cursor = conn.execute(
            "UPDATE users SET password_hash = ? WHERE email = ? AND role = 'admin'",
            (hash_password(password), email),
        )
        conn.commit()

        if cursor.rowcount == 1:
            print("Password updated. You can now log in.")
        else:
            print("No admin account matches that email.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()