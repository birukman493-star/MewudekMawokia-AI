from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends

from app.database.db import get_connection
from app.routes.auth_routes import require_role

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/overview")
def overview(user: dict = Depends(require_role("admin"))):
    conn = get_connection()
    try:
        total_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]

        role_rows = conn.execute(
            "SELECT role, COUNT(*) AS n FROM users GROUP BY role"
        ).fetchall()
        users_by_role = {row["role"]: row["n"] for row in role_rows}

        new_users_week = conn.execute(
            "SELECT COUNT(*) FROM users WHERE created_at >= datetime('now', '-7 days')"
        ).fetchone()[0]

        monitoring_now = conn.execute(
            "SELECT COUNT(*) FROM monitoring_sessions WHERE active = 1"
        ).fetchone()[0]

        falls_week = conn.execute(
            "SELECT COUNT(*) FROM fall_events "
            "WHERE detected_at >= datetime('now', '-7 days')"
        ).fetchone()[0]

        avg_row = conn.execute(
            "SELECT AVG((julianday(acknowledged_at) - julianday(detected_at)) * 86400.0) "
            "FROM fall_events "
            "WHERE acknowledged_at IS NOT NULL "
            "AND detected_at >= datetime('now', '-7 days')"
        ).fetchone()[0]
        avg_response_seconds = round(avg_row, 1) if avg_row is not None else None

        # Falls per day for the last 7 days (UTC, matching the database)
        today = datetime.now(timezone.utc).date()
        days = [today - timedelta(days=i) for i in range(6, -1, -1)]

        day_rows = conn.execute(
            "SELECT date(detected_at) AS day, COUNT(*) AS n FROM fall_events "
            "WHERE detected_at >= datetime('now', '-6 days', 'start of day') "
            "GROUP BY day"
        ).fetchall()
        counts = {row["day"]: row["n"] for row in day_rows}

        daily_falls = [
            {
                "date": day.isoformat(),
                "label": day.strftime("%a"),
                "count": counts.get(day.isoformat(), 0),
            }
            for day in days
        ]

        # Recent activity from falls, assignments, and new users
        events = []

        for row in conn.execute(
            "SELECT f.detected_at AS at, f.fall_type AS kind, u.full_name AS name "
            "FROM fall_events f JOIN users u ON u.id = f.patient_id "
            "ORDER BY f.detected_at DESC LIMIT 6"
        ).fetchall():
            events.append({
                "at": row["at"],
                "text": f"Fall ({row['kind']}) · {row['name']}",
            })

        for row in conn.execute(
            "SELECT a.created_at AS at, c.full_name AS caregiver, p.full_name AS patient "
            "FROM caregiver_assignments a "
            "JOIN users c ON c.id = a.caregiver_id "
            "JOIN users p ON p.id = a.patient_id "
            "ORDER BY a.created_at DESC LIMIT 6"
        ).fetchall():
            events.append({
                "at": row["at"],
                "text": f"{row['caregiver']} assigned to {row['patient']}",
            })

        for row in conn.execute(
            "SELECT created_at AS at, full_name AS name, role "
            "FROM users ORDER BY created_at DESC LIMIT 6"
        ).fetchall():
            events.append({
                "at": row["at"],
                "text": f"New {row['role']} registered · {row['name']}",
            })

        events.sort(key=lambda e: e["at"] or "", reverse=True)

    finally:
        conn.close()

    return {
        "total_users": total_users,
        "users_by_role": users_by_role,
        "new_users_week": new_users_week,
        "monitoring_now": monitoring_now,
        "falls_week": falls_week,
        "avg_response_seconds": avg_response_seconds,
        "daily_falls": daily_falls,
        "recent": events[:8],
    }


@router.get("/users")
def list_users(user: dict = Depends(require_role("admin"))):
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT u.id, u.full_name, u.email, u.role, u.created_at,
                   EXISTS (
                       SELECT 1 FROM monitoring_sessions m
                       WHERE m.patient_id = u.id AND m.active = 1
                   ) AS monitoring,
                   (SELECT COUNT(*) FROM caregiver_assignments a
                    WHERE a.patient_id = u.id) AS caregiver_count,
                   (SELECT COUNT(*) FROM caregiver_assignments a
                    WHERE a.caregiver_id = u.id) AS patient_count
            FROM users u
            ORDER BY u.created_at DESC
            """
        ).fetchall()
    finally:
        conn.close()

    return [
        {**dict(row), "monitoring": bool(row["monitoring"])}
        for row in rows
    ]