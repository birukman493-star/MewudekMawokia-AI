from fastapi import APIRouter, Depends

from app.database.db import get_connection
from app.routes.auth_routes import require_role

router = APIRouter(prefix="/api", tags=["dashboards"])


@router.get("/admin/dashboard")
def admin_dashboard(user: dict = Depends(require_role("admin"))):
    conn = get_connection()
    try:
        total = conn.execute("SELECT COUNT(*) AS n FROM users").fetchone()["n"]
        counts = conn.execute("SELECT role, COUNT(*) AS n FROM users GROUP BY role").fetchall()
    finally:
        conn.close()
    return {
        "user": user,
        "total_users": total,
        "users_by_role": {row["role"]: row["n"] for row in counts},
    }


@router.get("/caregiver/dashboard")
def caregiver_dashboard(user: dict = Depends(require_role("caregiver"))):
    return {"user": user, "message": "Caregiver dashboard. Assigned patients will appear here."}


@router.get("/patient/dashboard")
def patient_dashboard(user: dict = Depends(require_role("patient"))):
    return {"user": user, "message": "Patient dashboard. Your monitoring status will appear here."}