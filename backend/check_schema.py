from app.database.db import get_connection, init_db

init_db()
conn = get_connection()

columns = [row["name"] for row in conn.execute("PRAGMA table_info(users)")]
tables = [row["name"] for row in conn.execute(
    "SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name"
)]

print("users columns:", columns)
print("tables:", tables)

required_columns = ["is_active"]
required_tables = [
    "app_settings",
    "password_reset_tokens",
    "activity_logs",
    "assistance_requests",
    "fall_events",
    "monitoring_sessions",
    "user_profiles",
    "caregiver_assignments",
]

missing_columns = [c for c in required_columns if c not in columns]
missing_tables = [t for t in required_tables if t not in tables]

if missing_columns or missing_tables:
    print("MISSING columns:", missing_columns)
    print("MISSING tables:", missing_tables)
else:
    print("OK: all required columns and tables are present.")

conn.close()