import sqlite3
import time
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response, StreamingResponse
from pydantic import BaseModel

from app.database.db import get_connection
from app.routes.auth_routes import get_current_user, require_role
from app.services.monitor_service import monitor

router = APIRouter(prefix="/api", tags=["monitoring"])


class AssignIn(BaseModel):
    caregiver_id: int
    patient_id: int


class StartIn(BaseModel):
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class PreviewIn(BaseModel):
    enabled: bool


def clean_location(data: Optional[StartIn]):
    """Return (latitude, longitude) if both are valid, otherwise (None, None)."""
    if data is None or data.latitude is None or data.longitude is None:
        return None, None
    if not (-90 <= data.latitude <= 90 and -180 <= data.longitude <= 180):
        return None, None
    return data.latitude, data.longitude


def caregiver_is_assigned(conn, caregiver_id: int, patient_id: int) -> bool:
    row = conn.execute(
        "SELECT 1 FROM caregiver_assignments WHERE caregiver_id = ? AND patient_id = ?",
        (caregiver_id, patient_id),
    ).fetchone()
    return row is not None


# =====================================
# PATIENT: START / STOP MONITORING
# =====================================

@router.post("/monitor/start")
def start_monitoring(
    data: Optional[StartIn] = None,
    user: dict = Depends(require_role("patient")),
):
    try:
        session_id = monitor.start(patient_id=user["id"], started_by=user["id"])
    except RuntimeError as error:
        message = str(error)
        # Only one patient may be monitored at a time
        code = 409 if "already running" in message else 503
        raise HTTPException(code, message)

    latitude, longitude = clean_location(data)

    # Save the place label and the browser's location with this session
    conn = get_connection()
    try:
        profile = conn.execute(
            "SELECT place_label FROM user_profiles WHERE user_id = ?",
            (user["id"],),
        ).fetchone()

        conn.execute(
            "UPDATE monitoring_sessions "
            "SET place_label = ?, latitude = ?, longitude = ? WHERE id = ?",
            (
                profile["place_label"] if profile else None,
                latitude,
                longitude,
                session_id,
            ),
        )
        conn.commit()
    finally:
        conn.close()

    return {"session_id": session_id, "message": "Monitoring started."}


@router.post("/monitor/stop")
def stop_monitoring(user: dict = Depends(require_role("patient"))):
    status = monitor.get_status()

    # A patient can stop only their own session
    if not status["running"] or status["patient_id"] != user["id"]:
        raise HTTPException(404, "You are not being monitored right now.")

    monitor.stop()
    return {"message": "Monitoring stopped."}


# =====================================
# PATIENT: CAMERA VIEW (own camera only)
# =====================================

@router.post("/monitor/preview")
def set_camera_preview(data: PreviewIn, user: dict = Depends(require_role("patient"))):
    status = monitor.get_status()

    if not status["running"] or status["patient_id"] != user["id"]:
        raise HTTPException(409, "Start monitoring before turning on the preview.")

    monitor.set_preview(data.enabled)
    return {"preview": data.enabled}


@router.get("/monitor/preview.jpg")
def camera_preview_frame(user: dict = Depends(require_role("patient"))):
    status = monitor.get_status()

    if not status["running"] or status["patient_id"] != user["id"]:
        raise HTTPException(404, "Not monitoring.")

    jpeg = monitor.get_preview_jpeg()
    if jpeg is None:
        raise HTTPException(404, "Preview is off or no frame yet.")

    return Response(
        content=jpeg,
        media_type="image/jpeg",
        headers={"Cache-Control": "no-store"},
    )


@router.get("/monitor/stream.mjpeg")
def camera_stream(user: dict = Depends(require_role("patient"))):
    patient_id = user["id"]

    status = monitor.get_status()
    if not status["running"] or status["patient_id"] != patient_id:
        raise HTTPException(409, "Start monitoring first.")

    def frames():
        # Count this viewer, so frames are captured while the view is open
        monitor.add_viewer()
        last = None
        try:
            while True:
                status = monitor.get_status()
                if not status["running"] or status["patient_id"] != patient_id:
                    break

                jpeg = monitor.get_preview_jpeg()
                if jpeg is not None and jpeg is not last:
                    last = jpeg
                    header = (
                        b"--frame\r\n"
                        b"Content-Type: image/jpeg\r\n"
                        b"Content-Length: " + str(len(jpeg)).encode() + b"\r\n\r\n"
                    )
                    yield header + jpeg + b"\r\n"

                time.sleep(0.03)
        finally:
            monitor.remove_viewer()

    return StreamingResponse(
        frames(),
        media_type="multipart/x-mixed-replace; boundary=frame",
        headers={"Cache-Control": "no-store"},
    )


# =====================================
# LIVE STATUS (patient, caregiver, admin)
# =====================================

@router.get("/monitor/status")
def monitoring_status(
    patient_id: Optional[int] = None,
    user: dict = Depends(get_current_user),
):
    conn = get_connection()
    try:
        if user["role"] == "patient":
            target_id = user["id"]
            if patient_id is not None and patient_id != user["id"]:
                raise HTTPException(403, "You can only view your own status.")

        elif user["role"] == "caregiver":
            if patient_id is None:
                raise HTTPException(400, "patient_id is required.")
            if not caregiver_is_assigned(conn, user["id"], patient_id):
                raise HTTPException(403, "This patient is not assigned to you.")
            target_id = patient_id

        else:  # admin
            if patient_id is None:
                raise HTTPException(400, "patient_id is required.")
            target_id = patient_id
    finally:
        conn.close()

    status = monitor.get_status()

    # Only report live data for the patient being asked about
    if status["running"] and status["patient_id"] == target_id:
        return status

    return {
        "running": False,
        "patient_id": target_id,
        "detection_status": "Not monitoring",
    }


# =====================================
# PATIENT: OWN FALL HISTORY
# =====================================

@router.get("/patient/falls")
def my_falls(user: dict = Depends(require_role("patient"))):
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT f.id, f.fall_type, f.detected_at, f.body_angle, f.baseline_drop, "
            "f.acknowledged_at, s.place_label, s.latitude, s.longitude "
            "FROM fall_events f "
            "LEFT JOIN monitoring_sessions s ON s.id = f.session_id "
            "WHERE f.patient_id = ? ORDER BY f.detected_at DESC LIMIT 100",
            (user["id"],),
        ).fetchall()
    finally:
        conn.close()
    return [dict(row) for row in rows]


# =====================================
# CAREGIVER: ASSIGNED PATIENTS AND FALLS
# =====================================

@router.get("/caregiver/patients")
def my_patients(user: dict = Depends(require_role("caregiver"))):
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT u.id, u.full_name, u.email FROM caregiver_assignments a "
            "JOIN users u ON u.id = a.patient_id "
            "WHERE a.caregiver_id = ? ORDER BY u.full_name",
            (user["id"],),
        ).fetchall()
    finally:
        conn.close()
    return [dict(row) for row in rows]


@router.get("/caregiver/patients/{patient_id}/falls")
def patient_falls(patient_id: int, user: dict = Depends(require_role("caregiver"))):
    conn = get_connection()
    try:
        if not caregiver_is_assigned(conn, user["id"], patient_id):
            raise HTTPException(403, "This patient is not assigned to you.")

        rows = conn.execute(
            "SELECT f.id, f.fall_type, f.detected_at, f.body_angle, f.baseline_drop, "
            "f.acknowledged_by, f.acknowledged_at, s.place_label, s.latitude, s.longitude "
            "FROM fall_events f "
            "LEFT JOIN monitoring_sessions s ON s.id = f.session_id "
            "WHERE f.patient_id = ? ORDER BY f.detected_at DESC LIMIT 100",
            (patient_id,),
        ).fetchall()
    finally:
        conn.close()
    return [dict(row) for row in rows]


@router.post("/caregiver/falls/{fall_id}/acknowledge")
def acknowledge_fall(fall_id: int, user: dict = Depends(require_role("caregiver"))):
    conn = get_connection()
    try:
        fall = conn.execute(
            "SELECT id, patient_id FROM fall_events WHERE id = ?", (fall_id,)
        ).fetchone()

        if fall is None:
            raise HTTPException(404, "Fall event not found.")

        if not caregiver_is_assigned(conn, user["id"], fall["patient_id"]):
            raise HTTPException(403, "This patient is not assigned to you.")

        conn.execute(
            "UPDATE fall_events SET acknowledged_by = ?, acknowledged_at = CURRENT_TIMESTAMP "
            "WHERE id = ? AND acknowledged_by IS NULL",
            (user["id"], fall_id),
        )
        conn.commit()
    finally:
        conn.close()

    return {"message": "Fall acknowledged."}


# =====================================
# ADMIN: CAREGIVER ASSIGNMENTS
# =====================================

@router.post("/admin/assignments", status_code=201)
def assign_caregiver(data: AssignIn, user: dict = Depends(require_role("admin"))):
    conn = get_connection()
    try:
        caregiver = conn.execute(
            "SELECT id FROM users WHERE id = ? AND role = 'caregiver'",
            (data.caregiver_id,),
        ).fetchone()
        patient = conn.execute(
            "SELECT id FROM users WHERE id = ? AND role = 'patient'",
            (data.patient_id,),
        ).fetchone()

        if caregiver is None:
            raise HTTPException(400, "caregiver_id does not belong to a caregiver.")
        if patient is None:
            raise HTTPException(400, "patient_id does not belong to a patient.")

        try:
            conn.execute(
                "INSERT INTO caregiver_assignments (caregiver_id, patient_id, assigned_by) "
                "VALUES (?, ?, ?)",
                (data.caregiver_id, data.patient_id, user["id"]),
            )
            conn.commit()
        except sqlite3.IntegrityError:
            raise HTTPException(409, "This caregiver is already assigned to this patient.")
    finally:
        conn.close()

    return {"message": "Caregiver assigned to patient."}


@router.get("/admin/assignments")
def list_assignments(user: dict = Depends(require_role("admin"))):
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT a.id, a.caregiver_id, c.full_name AS caregiver_name, "
            "a.patient_id, p.full_name AS patient_name, a.created_at "
            "FROM caregiver_assignments a "
            "JOIN users c ON c.id = a.caregiver_id "
            "JOIN users p ON p.id = a.patient_id "
            "ORDER BY a.created_at DESC"
        ).fetchall()
    finally:
        conn.close()
    return [dict(row) for row in rows]