import time

from app.database.db import init_db, get_connection
from app.services.monitor_service import monitor

init_db()

conn = get_connection()
patient = conn.execute(
    "SELECT id FROM users WHERE role = 'patient' LIMIT 1"
).fetchone()
conn.close()

if patient is None:
    raise SystemExit("Create a patient account first.")

patient_id = patient["id"]

session_id = monitor.start(patient_id, patient_id)
print(f"Monitoring started (session {session_id}). Stand in view, then try a sit or a slow lean.")

try:
    for _ in range(30):
        s = monitor.get_status()
        print(
            f"Posture: {s['posture']} | Activity: {s['activity']} | "
            f"Direction: {s['direction']} | Fall: {s['fall_state']} | "
            f"Status: {s['detection_status']} | Error: {s['error']}"
        )
        time.sleep(1)
finally:
    monitor.stop()
    print("Monitoring stopped.")

conn = get_connection()
falls = conn.execute(
    "SELECT fall_type, detected_at, body_angle, baseline_drop "
    "FROM fall_events WHERE session_id = ?",
    (session_id,),
).fetchall()
conn.close()

print(f"Fall events saved for this session: {len(falls)}")
for row in falls:
    print(dict(row))