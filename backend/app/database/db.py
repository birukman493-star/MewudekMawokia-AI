import os
import sqlite3
from pathlib import Path

# Database file. On Render, set DB_PATH to the persistent disk path.
# Locally, the default is backend/safemotion.db.
DB_PATH = Path(os.getenv("DB_PATH", Path(__file__).resolve().parents[2] / "safemotion.db"))


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    # Enforce foreign keys (SQLite leaves them off by default)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('admin', 'caregiver', 'patient')),
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- Which caregiver is responsible for which patient (set by admin)
CREATE TABLE IF NOT EXISTS caregiver_assignments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    caregiver_id INTEGER NOT NULL,
    patient_id INTEGER NOT NULL,
    assigned_by INTEGER NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (caregiver_id, patient_id),
    FOREIGN KEY (caregiver_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (patient_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (assigned_by) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_assignments_patient
ON caregiver_assignments(patient_id);

-- One row per monitoring run (place and location saved when monitoring starts)
CREATE TABLE IF NOT EXISTS monitoring_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL,
    started_by INTEGER NOT NULL,
    started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ended_at TEXT,
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    place_label TEXT,
    latitude REAL,
    longitude REAL,
    FOREIGN KEY (patient_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (started_by) REFERENCES users(id) ON DELETE CASCADE
);

-- Only one session may have active = 1 at any time
CREATE UNIQUE INDEX IF NOT EXISTS one_active_monitoring_session
ON monitoring_sessions(active)
WHERE active = 1;

-- One row per confirmed fall (no raw video)
CREATE TABLE IF NOT EXISTS fall_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    patient_id INTEGER NOT NULL,
    fall_type TEXT NOT NULL CHECK (
        fall_type IN ('Quick Fall', 'Slow Fall', 'Collapse', 'Unknown')
    ),
    detected_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    body_angle REAL,
    baseline_drop REAL,
    acknowledged_by INTEGER,
    acknowledged_at TEXT,
    FOREIGN KEY (session_id) REFERENCES monitoring_sessions(id) ON DELETE CASCADE,
    FOREIGN KEY (patient_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (acknowledged_by) REFERENCES users(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_fall_events_patient
ON fall_events(patient_id, detected_at);

-- Contact details and place label (one row per user, optional)
CREATE TABLE IF NOT EXISTS user_profiles (
    user_id INTEGER PRIMARY KEY,
    phone TEXT,
    place_label TEXT,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- "Request caregiver assistance" from a patient (place and location saved)
CREATE TABLE IF NOT EXISTS assistance_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'acknowledged')),
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    acknowledged_by INTEGER,
    acknowledged_at TEXT,
    place_label TEXT,
    latitude REAL,
    longitude REAL,
    FOREIGN KEY (patient_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (acknowledged_by) REFERENCES users(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_assistance_patient
ON assistance_requests(patient_id, status);
"""

# Columns added after the first version. Older databases get them here.
ADDED_COLUMNS = {
    "user_profiles": {"place_label": "TEXT"},
    "monitoring_sessions": {"place_label": "TEXT", "latitude": "REAL", "longitude": "REAL"},
    "assistance_requests": {"place_label": "TEXT", "latitude": "REAL", "longitude": "REAL"},
}


def _add_missing_columns(conn: sqlite3.Connection) -> None:
    for table, columns in ADDED_COLUMNS.items():
        existing = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})")}
        for name, kind in columns.items():
            if name not in existing:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {kind}")


def init_db() -> None:
    conn = get_connection()
    try:
        conn.executescript(SCHEMA)
        _add_missing_columns(conn)
        conn.commit()
    finally:
        conn.close()