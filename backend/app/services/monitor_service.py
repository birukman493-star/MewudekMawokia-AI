import threading
import time
from datetime import datetime

import cv2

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

# Camera view settings (kept in memory only, never saved to disk)
PREVIEW_WIDTH = 640
PREVIEW_QUALITY = 75
DRAW_VISIBILITY = 0.3

# Resting and sleeping estimates (heuristic; tune after testing with your camera)
LYING_ANGLE = 55.0          # body angle in degrees at or above this means lying down
SLEEP_AFTER_SECONDS = 120   # lying still this long is recorded as Sleeping
REST_AFTER_SECONDS = 300    # sitting still this long is recorded as Resting
ACTIVITY_LOG_SECONDS = 10   # one activity record every 10 seconds

# Body connections drawn on the camera view
POSE_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 7),
    (0, 4), (4, 5), (5, 6), (6, 8),
    (11, 12), (11, 13), (13, 15), (12, 14), (14, 16),
    (15, 17), (15, 19), (15, 21), (16, 18), (16, 20), (16, 22),
    (11, 23), (12, 24), (23, 24),
    (23, 25), (25, 27), (27, 29), (29, 31), (27, 31),
    (24, 26), (26, 28), (28, 30), (30, 32), (28, 32),
]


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
        "rest_state": "Absent",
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


class _RestTracker:
    """Remembers how long the person has been lying or sitting still."""

    def __init__(self):
        self.lying_since = None
        self.sitting_since = None

    def reset(self):
        self.lying_since = None
        self.sitting_since = None


def classify_state(status, now, tracker):
    if not status.get("human_detected"):
        tracker.reset()
        return "Absent"

    if status.get("fall_state", "Normal") != "Normal":
        tracker.reset()
        return "Fall"

    if status.get("activity") in ("Walking", "Walking in Place"):
        tracker.reset()
        return "Walking"

    if status.get("body_angle", 0.0) >= LYING_ANGLE:
        tracker.sitting_since = None
        if tracker.lying_since is None:
            tracker.lying_since = now
        if now - tracker.lying_since >= SLEEP_AFTER_SECONDS:
            return "Sleeping"
        return "Lying"

    tracker.lying_since = None

    if status.get("posture") == "Sitting":
        if tracker.sitting_since is None:
            tracker.sitting_since = now
        if now - tracker.sitting_since >= REST_AFTER_SECONDS:
            return "Resting"
        return "Sitting"

    tracker.sitting_since = None

    if status.get("posture") == "Standing":
        return "Standing"

    return "Other"


class MonitorService:

    def __init__(self):
        self._control_lock = threading.Lock()   # serialises start / stop
        self._status_lock = threading.Lock()    # protects the status dict
        self._thread = None
        self._stop_event = None
        self._status = _idle_status()

        # Camera view state (in memory only)
        self._preview_enabled = False
        self._latest_jpeg = None
        self._preview_lock = threading.Lock()
        self._viewers = 0

    # =====================================
    # PUBLIC API (used by routes)
    # =====================================

    def get_status(self):
        with self._status_lock:
            return dict(self._status)

    def is_running(self):
        return self._thread is not None and self._thread.is_alive()

    def set_preview(self, enabled: bool):
        with self._preview_lock:
            self._preview_enabled = enabled
            if not enabled:
                self._viewers = 0
                self._latest_jpeg = None

    def add_viewer(self):
        # Capture frames while at least one patient page is watching
        with self._preview_lock:
            self._viewers += 1
            self._preview_enabled = True

    def remove_viewer(self):
        with self._preview_lock:
            self._viewers = max(0, self._viewers - 1)
            if self._viewers == 0:
                self._preview_enabled = False
                self._latest_jpeg = None

    def get_preview_jpeg(self):
        with self._preview_lock:
            return self._latest_jpeg

    def start(self, patient_id, started_by):
        with self._control_lock:

            if self.is_running():
                raise RuntimeError("Monitoring is already running.")

            # Start with the camera view off, so no old frame is shown
            self.set_preview(False)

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
        tracker = _RestTracker()
        last_log = 0.0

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

                now = time.monotonic()
                state = classify_state(status, now, tracker)

                status.update(
                    running=True,
                    patient_id=patient_id,
                    session_id=session_id,
                    error=None,
                    updated_at=_now(),
                    rest_state=state,
                )

                # Build the camera view only while a patient page is watching
                if self._preview_enabled:
                    self._store_preview(frame, people)

                # Save an activity sample every few seconds
                if now - last_log >= ACTIVITY_LOG_SECONDS:
                    last_log = now
                    self._log_activity(
                        session_id, patient_id, state,
                        status["posture"], status["activity"],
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
            self.set_preview(False)
            camera.release()
            detector.close()
            self._end_session(session_id)
            self._update(
                running=False,
                human_detected=False,
                detection_status="Stopped",
                rest_state="Absent",
                updated_at=_now(),
            )

    # =====================================
    # CAMERA VIEW (selfie style, with skeleton)
    # =====================================

    def _store_preview(self, frame, people):
        height, width = frame.shape[:2]
        small = cv2.resize(frame, (PREVIEW_WIDTH, int(height * PREVIEW_WIDTH / width)))

        # Mirror the view, like a selfie camera
        canvas = cv2.flip(small, 1)
        canvas_h, canvas_w = canvas.shape[:2]

        # Skeleton only. The dashboard shows the text as chips over the image.
        if people:
            _draw_skeleton(canvas, people[0], canvas_w, canvas_h)

        ok, buffer = cv2.imencode(
            ".jpg", canvas, [cv2.IMWRITE_JPEG_QUALITY, PREVIEW_QUALITY]
        )
        if ok:
            with self._preview_lock:
                self._latest_jpeg = buffer.tobytes()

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

    def _log_activity(self, session_id, patient_id, state, posture, activity):
        conn = get_connection()
        try:
            conn.execute(
                "INSERT INTO activity_logs "
                "(session_id, patient_id, state, posture, activity, seconds) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (session_id, patient_id, state, posture, activity, ACTIVITY_LOG_SECONDS),
            )
            conn.commit()
        except Exception as error:
            self._update(error=f"Could not save activity: {error}")
        finally:
            conn.close()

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


# =====================================
# DRAWING HELPER (for the camera view)
# =====================================

def _draw_skeleton(canvas, person, width, height):
    """Draw the body landmarks and bones on the mirrored view."""
    points = {}

    for index, landmark in enumerate(person):
        visibility = getattr(landmark, "visibility", 1.0)
        if visibility is None or visibility < DRAW_VISIBILITY:
            continue

        # x is flipped because the view is mirrored
        x = int((1.0 - landmark.x) * width)
        y = int(landmark.y * height)

        if 0 <= x < width and 0 <= y < height:
            points[index] = (x, y)

    for start, end in POSE_CONNECTIONS:
        if start in points and end in points:
            cv2.line(canvas, points[start], points[end], (255, 0, 0), 3, cv2.LINE_AA)

    for x, y in points.values():
        cv2.circle(canvas, (x, y), 6, (255, 255, 255), -1, cv2.LINE_AA)
        cv2.circle(canvas, (x, y), 4, (0, 255, 0), -1, cv2.LINE_AA)


# One shared instance for the whole server
monitor = MonitorService()