import threading
import time
from datetime import datetime

from app.database.db import get_connection
from app.vision.camera import Camera
from app.vision.pose_detector import PoseDetector
from app.vision.movement_analyzer import MovementAnalyzer

# Landmarks that must be visible before posture analysis runs.
# Ankles are not required here: MovementAnalyzer.detect_standing()
# applies its own checks and handles missing ankles itself.
POSTURE_INDICES = [11, 12, 23, 24, 25, 26]   # shoulders, hips, knees

VISIBILITY_THRESHOLD = 0.25   # matches MovementAnalyzer.visibility_threshold
ALLOWED_FALL_TYPES = {"Quick Fall", "Slow Fall", "Collapse"}


def _visible(landmarks, indices, threshold=VISIBILITY_THRESHOLD):
    if landmarks is None or len(landmarks) < 29:
        return False
    for index in indices:
        visibility = getattr(landmarks[index], "visibility", 1.0)
        if visibility is None or visibility < threshold:
            return False
    return True


def _now():
    return datetime.now().isoformat(timespec="seconds")


def _idle_status():
    return {
        "running": False,
        "patient_id": None,
        "session_id": None,
        "human_detected": False,
        "posture": "Unknown",
        "activity": "Stationary",
        "direction": "Stationary",
        "movement_score": 0.0,
        "fall_state": "Normal",
        "fall_type": "None",
        "body_angle": 0.0,
        "baseline_drop": 0.0,
        "detection_status": "Idle",
        "error": None,
        "updated_at": None,
    }


def _fall_fields(fall):
    return {
        "fall_state": fall["fall_state"],
        "fall_type": fall["fall_type"],
        "body_angle": fall["body_angle"],
        "baseline_drop": fall["baseline_drop"],
        "detection_status": fall["detection_status"],
    }


class MonitorService:

    def __init__(self):
        self._control_lock = threading.Lock()   # serialises start / stop
        self._status_lock = threading.Lock()    # protects the status dict
        self._thread = None
        self._stop_event = None
        self._status = _idle_status()

    # =====================================
    # PUBLIC API (used by routes)
    # =====================================

    def get_status(self):
        with self._status_lock:
            return dict(self._status)

    def is_running(self):
        return self._thread is not None and self._thread.is_alive()

    def start(self, patient_id, started_by):
        with self._control_lock:

            if self.is_running():
                raise RuntimeError("Monitoring is already running.")

            camera = Camera()
            if not camera.is_available():
                camera.release()
                raise RuntimeError("Webcam not available.")

            try:
                detector = PoseDetector()
            except Exception:
                camera.release()
                raise

            analyzer = MovementAnalyzer()

            # Close any session left open by a crash, then open a new one
            conn = get_connection()
            try:
                conn.execute(
                    "UPDATE monitoring_sessions "
                    "SET active = 0, ended_at = CURRENT_TIMESTAMP "
                    "WHERE active = 1"
                )
                cursor = conn.execute(
                    "INSERT INTO monitoring_sessions (patient_id, started_by) "
                    "VALUES (?, ?)",
                    (patient_id, started_by),
                )
                session_id = cursor.lastrowid
                conn.commit()
            finally:
                conn.close()

            with self._status_lock:
                self._status = _idle_status()
                self._status.update(
                    running=True,
                    patient_id=patient_id,
                    session_id=session_id,
                    detection_status="Starting",
                    updated_at=_now(),
                )

            self._stop_event = threading.Event()
            self._thread = threading.Thread(
                target=self._run,
                args=(session_id, patient_id, self._stop_event,
                      camera, detector, analyzer),
                daemon=True,
            )
            self._thread.start()
            return session_id

    def stop(self):
        with self._control_lock:
            if not self.is_running():
                return False
            self._stop_event.set()
            self._thread.join(timeout=5)
            return True

    # =====================================
    # BACKGROUND LOOP
    # =====================================

    def _run(self, session_id, patient_id, stop_event, camera, detector, analyzer):

        last_fall_state = "Normal"

        try:
            while not stop_event.is_set():

                frame = camera.get_frame()

                if frame is None:
                    self._update(error="Camera frame unavailable.")
                    break

                # detect_all() converts BGR to RGB internally
                detection = detector.detect_all(frame)

                people = detection.get("pose_landmarks") or []
                worlds = detection.get("pose_world_landmarks") or []

                status = self._analyze(people, worlds, analyzer)
                status.update(
                    running=True,
                    patient_id=patient_id,
                    session_id=session_id,
                    error=None,
                    updated_at=_now(),
                )

                # Save only when a fall is confirmed for the first time
                if (
                    status["fall_state"] == "Fall Detected"
                    and last_fall_state != "Fall Detected"
                ):
                    self._save_fall_event(session_id, patient_id, status)

                last_fall_state = status["fall_state"]
                self._update(**status)

                time.sleep(0.01)

        except Exception as error:
            self._update(error=str(error))

        finally:
            camera.release()
            detector.close()
            self._end_session(session_id)
            self._update(
                running=False,
                human_detected=False,
                detection_status="Stopped",
                updated_at=_now(),
            )

    # =====================================
    # ANALYSIS (mirrors the integrated test script)
    # =====================================

    def _analyze(self, people, worlds, analyzer):

        status = _idle_status()

        if not people:

            analyzer.reset_walking_history()
            analyzer.angle_history.clear()
            analyzer.current_movement = "Other"
            analyzer.candidate_state = None
            analyzer.candidate_since = None

            fall = analyzer.analyze_fall(None)

            status.update(_fall_fields(fall))
            status.update(
                human_detected=False,
                detection_status="No human detected",
            )
            return status

        person_2d = people[0]
        person_3d = worlds[0] if worlds else None

        # Posture uses 3D landmarks
        if person_3d is not None and _visible(person_3d, POSTURE_INDICES):
            posture = analyzer.detect_standing(person_3d)["movement"]
        else:
            analyzer.current_movement = "Other"
            analyzer.candidate_state = None
            analyzer.candidate_since = None
            analyzer.angle_history.clear()
            posture = "3D unavailable"

        # Walking uses 2D landmarks (returns "Stationary" while Sitting)
        walking = analyzer.analyze_walking(person_2d)

        # Falls use 2D landmarks
        fall = analyzer.analyze_fall(person_2d)

        status.update(_fall_fields(fall))
        status.update(
            human_detected=True,
            posture=posture,
            activity=walking["activity"],
            direction=walking["walking_direction"],
            movement_score=walking["movement_score"],
        )
        return status

    # =====================================
    # DATABASE WRITES
    # =====================================

    def _save_fall_event(self, session_id, patient_id, status):

        fall_type = (
            status["fall_type"]
            if status["fall_type"] in ALLOWED_FALL_TYPES
            else "Unknown"
        )

        conn = get_connection()
        try:
            conn.execute(
                "INSERT INTO fall_events "
                "(session_id, patient_id, fall_type, body_angle, baseline_drop) "
                "VALUES (?, ?, ?, ?, ?)",
                (
                    session_id,
                    patient_id,
                    fall_type,
                    status["body_angle"],
                    status["baseline_drop"],
                ),
            )
            conn.commit()
        except Exception as error:
            # Keep monitoring even if one write fails
            self._update(error=f"Could not save fall event: {error}")
        finally:
            conn.close()

    def _end_session(self, session_id):

        conn = get_connection()
        try:
            conn.execute(
                "UPDATE monitoring_sessions "
                "SET active = 0, ended_at = CURRENT_TIMESTAMP "
                "WHERE id = ?",
                (session_id,),
            )
            conn.commit()
        finally:
            conn.close()

    # =====================================
    # HELPERS
    # =====================================

    def _update(self, **values):
        with self._status_lock:
            self._status.update(values)


# One shared instance for the whole server
monitor = MonitorService()