import sqlite3

from app.database.db import get_connection, init_db

init_db()
conn = get_connection()

tables = [
    row["name"]
    for row in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    )
]
print("Tables:", tables)

patient = conn.execute(
    "SELECT id FROM users WHERE role = 'patient' LIMIT 1"
).fetchone()

if patient is None:
    print("Register at least one patient first, then run this again.")
else:
    pid = patient["id"]

    # First active session should succeed
    cur = conn.execute(
        "INSERT INTO monitoring_sessions (patient_id, started_by) VALUES (?, ?)",
        (pid, pid),
    )
    first_id = cur.lastrowid
    conn.commit()

    # Second active session should be rejected
    try:
        conn.execute(
            "INSERT INTO monitoring_sessions (patient_id, started_by) VALUES (?, ?)",
            (pid, pid),
        )
        conn.commit()
        print("FAIL: a second active session was accepted")
    except sqlite3.IntegrityError:
        print("OK: second active session rejected")

    # Clean up the test row
    conn.execute("DELETE FROM monitoring_sessions WHERE id = ?", (first_id,))
    conn.commit()

conn.close()