import re
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.database.db import get_connection
from app.routes.auth_routes import get_current_user, require_role
from app.routes.monitor_routes import caregiver_is_assigned

router = APIRouter(prefix="/api", tags=["assistance"])

PHONE_PATTERN = re.compile(r"^\+?[0-9 ()-]{7,20}$")


class PhoneIn(BaseModel):
    phone: str


class PlaceIn(BaseModel):
    place_label: str


class LocationIn(BaseModel):
    latitude: Optional[float] = None
    longitude: Optional[float] = None


def clean_location(data):
    if data is None or data.latitude is None or data.longitude is None:
        return None, None
    if not (-90 <= data.latitude <= 90 and -180 <= data.longitude <= 180):
        return None, None
    return data.latitude, data.longitude


# =====================================
# PROFILE: PHONE AND PLACE (any signed-in user)
# =====================================

@router.get("/profile")
def my_profile(user: dict = Depends(get_current_user)):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT phone, place_label FROM user_profiles WHERE user_id = ?",
            (user["id"],),
        ).fetchone()
    finally:
        conn.close()

    return {
        **user,
        "phone": row["phone"] if row else None,
        "place_label": row["place_label"] if row else None,
    }


@router.put("/profile/phone")
def save_phone(data: PhoneIn, user: dict = Depends(get_current_user)):
    phone = data.phone.strip()

    if phone and not PHONE_PATTERN.match(phone):
        raise HTTPException(
            400, "Enter a valid phone number, for example +251 911 234 567."
        )

    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO user_profiles (user_id, phone) VALUES (?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET phone = excluded.phone",
            (user["id"], phone or None),
        )
        conn.commit()
    finally:
        conn.close()

    return {"phone": phone or None}


@router.put("/profile/place")
def save_place(data: PlaceIn, user: dict = Depends(get_current_user)):
    place = data.place_label.strip()[:80]

    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO user_profiles (user_id, place_label) VALUES (?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET place_label = excluded.place_label",
            (user["id"], place or None),
        )
        conn.commit()
    finally:
        conn.close()

    return {"place_label": place or None}


# =====================================
# CONTACTS
# =====================================

@router.get("/patient/caregivers")
def my_caregivers(user: dict = Depends(require_role("patient"))):
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT u.id, u.full_name, p.phone FROM caregiver_assignments a "
            "JOIN users u ON u.id = a.caregiver_id "
            "LEFT JOIN user_profiles p ON p.user_id = u.id "
            "WHERE a.patient_id = ? ORDER BY u.full_name",
            (user["id"],),
        ).fetchall()
    finally:
        conn.close()

    return [dict(row) for row in rows]


@router.get("/caregiver/contacts")
def patient_contacts(user: dict = Depends(require_role("caregiver"))):
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT u.id, u.full_name, p.phone FROM caregiver_assignments a "
            "JOIN users u ON u.id = a.patient_id "
            "LEFT JOIN user_profiles p ON p.user_id = u.id "
            "WHERE a.caregiver_id = ? ORDER BY u.full_name",
            (user["id"],),
        ).fetchall()
    finally:
        conn.close()

    return [dict(row) for row in rows]


# =====================================
# PATIENT: REQUEST ASSISTANCE
# =====================================

@router.post("/patient/assistance-requests", status_code=201)
def request_assistance(
    data: LocationIn | None = None,
    user: dict = Depends(require_role("patient")),
):
    latitude, longitude = clean_location(data)

    conn = get_connection()
    try:
        assigned = conn.execute(
            "SELECT 1 FROM caregiver_assignments WHERE patient_id = ? LIMIT 1",
            (user["id"],),
        ).fetchone()

        if assigned is None:
            raise HTTPException(400, "No caregiver is assigned to you yet.")

        # Don't create a second request while one is still open
        open_request = conn.execute(
            "SELECT id, patient_id, status, created_at FROM assistance_requests "
            "WHERE patient_id = ? AND status = 'open' ORDER BY id DESC LIMIT 1",
            (user["id"],),
        ).fetchone()

        if open_request:
            return dict(open_request)

        profile = conn.execute(
            "SELECT place_label FROM user_profiles WHERE user_id = ?",
            (user["id"],),
        ).fetchone()

        cursor = conn.execute(
            "INSERT INTO assistance_requests "
            "(patient_id, place_label, latitude, longitude) VALUES (?, ?, ?, ?)",
            (
                user["id"],
                profile["place_label"] if profile else None,
                latitude,
                longitude,
            ),
        )
        conn.commit()

        row = conn.execute(
            "SELECT id, patient_id, status, created_at FROM assistance_requests "
            "WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()
    finally:
        conn.close()

    return dict(row)


@router.get("/patient/assistance-requests/latest")
def my_latest_request(user: dict = Depends(require_role("patient"))):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT id, status, created_at, acknowledged_at FROM assistance_requests "
            "WHERE patient_id = ? ORDER BY id DESC LIMIT 1",
            (user["id"],),
        ).fetchone()
    finally:
        conn.close()

    return dict(row) if row else None


# =====================================
# CAREGIVER: RESPOND TO ASSISTANCE
# =====================================

@router.get("/caregiver/assistance-requests")
def open_assistance(user: dict = Depends(require_role("caregiver"))):
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT r.id, r.patient_id, r.created_at, r.place_label, "
            "r.latitude, r.longitude, "
            "u.full_name AS patient_name, p.phone AS patient_phone "
            "FROM assistance_requests r "
            "JOIN caregiver_assignments a "
            "  ON a.patient_id = r.patient_id AND a.caregiver_id = ? "
            "JOIN users u ON u.id = r.patient_id "
            "LEFT JOIN user_profiles p ON p.user_id = r.patient_id "
            "WHERE r.status = 'open' ORDER BY r.created_at DESC",
            (user["id"],),
        ).fetchall()
    finally:
        conn.close()

    return [dict(row) for row in rows]


@router.post("/caregiver/assistance-requests/{request_id}/acknowledge")
def acknowledge_assistance(request_id: int, user: dict = Depends(require_role("caregiver"))):
    conn = get_connection()
    try:
        req = conn.execute(
            "SELECT id, patient_id FROM assistance_requests WHERE id = ?",
            (request_id,),
        ).fetchone()

        if req is None:
            raise HTTPException(404, "Request not found.")

        if not caregiver_is_assigned(conn, user["id"], req["patient_id"]):
            raise HTTPException(403, "This patient is not assigned to you.")

        conn.execute(
            "UPDATE assistance_requests "
            "SET status = 'acknowledged', acknowledged_by = ?, "
            "    acknowledged_at = CURRENT_TIMESTAMP "
            "WHERE id = ? AND status = 'open'",
            (user["id"], request_id),
        )
        conn.commit()
    finally:
        conn.close()

    return {"message": "Request acknowledged."}