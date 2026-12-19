import getpass

from app.database.db import get_connection
from app.services.auth_service import (
    create_access_token,
    decode_token,
    verify_password,
)

email = input("Patient email: ").strip().lower()
password = getpass.getpass("Patient password (hidden): ")

conn = get_connection()
try:
    row = conn.execute(
        "SELECT id, full_name, role, password_hash FROM users WHERE email = ?",
        (email,),
    ).fetchone()
finally:
    conn.close()

if row is None or not verify_password(password, row["password_hash"]):
    print("PROBLEM: email or password is wrong.")
    raise SystemExit(1)

print(f"Login OK: {row['full_name']} (role: {row['role']})")

token = create_access_token(row["id"], row["role"])
payload = decode_token(token)
print(f"Token check OK: user id {payload['sub']}")

print("\nCopy the line below into the Token box in ws_test.html:\n")
print(token)
print("\nThe token is valid for 12 hours. Do not share it.")