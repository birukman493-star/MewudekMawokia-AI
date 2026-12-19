import time
from collections import Counter

from app.database.db import init_db, get_connection
from app.services.monitor_service import monitor

RUN_SECONDS = 90

init_db()

conn = get_connection()
patient = conn.execute(
    "SELECT id, full_name FROM users WHERE role = 'patient' LIMIT 1"
).fetchone()
conn.close()

if patient is None:
    raise SystemExit("Create a patient account first.")

patient_id = patient["id"]

session_id = monitor.start(patient_id, patient_id)
print(f"Monitoring started for {patient['full_name']} (session {session_id}).")
print("Sequence: stand 10s, sit 10s then stand, lower slowly to the cushion, stay still 5s.")
print("-" * 110)

fall_states = Counter()
start = time.time()

try:
    while time.time() - start < RUN_SECONDS:
        s = monitor.get_status()
        elapsed = int(time.time() - start)

        fall_states[s["fall_state"]] += 1

        print(
            f"[{elapsed:>3}s] "
            f"Posture: {s['posture']:<16} | "
            f"Activity: {s['activity']:<18} | "
            f"Fall: {s['fall_state']:<15} | "
            f"Status: {s['detection_status']:<26} | "
            f"Angle: {s['body_angle']:>6} | "
            f"Drop: {s['baseline_drop']:>7} | "
            f"Error: {s['error']}"
        )

        time.sleep(1)
finally:
    monitor.stop()
    print("-" * 110)
    print("Monitoring stopped.")

conn = get_connection()
falls = conn.execute(
    "SELECT fall_type, detected_at, body_angle, baseline_drop "
    "FROM fall_events WHERE session_id = ?",
    (session_id,),
).fetchall()
conn.close()

print(f"Fall states seen: {dict(fall_states)}")
print(f"Fall events saved for this session: {len(falls)}")
for row in falls:
    print(dict(row))