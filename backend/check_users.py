from app.database.db import DB_PATH, get_connection, init_db

init_db()
print("Database file:", DB_PATH)

conn = get_connection()
rows = conn.execute(
    "SELECT id, full_name, email, role FROM users ORDER BY id"
).fetchall()
conn.close()

if not rows:
    print("No users in the database.")
for row in rows:
    print(dict(row))