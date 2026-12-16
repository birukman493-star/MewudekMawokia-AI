
import time
import cv2
import mediapipe as mp

from mediapipe.tasks import python
from mediapipe.tasks.python import vision


class PoseDetector:

    def __init__(self):

        # =====================================
        # 1. MODEL CONFIGURATION
        # =====================================

        model_path = "app/vision/models/pose_landmarker_lite.task"

        base_options = python.BaseOptions(
            model_asset_path=model_path
        )

        options = vision.PoseLandmarkerOptions(
            base_options=base_options,
            running_mode=vision.RunningMode.VIDEO,

            # Detect one person
            num_poses=1,

            # Detection confidence thresholds
            min_pose_detection_confidence=0.3,
            min_pose_presence_confidence=0.3,
            min_tracking_confidence=0.3
        )

        self.detector = vision.PoseLandmarker.create_from_options(
            options
        )

        self.last_timestamp_ms = -1

    # =====================================
    # 2. DETECT ALL LANDMARKS
    # =====================================

    def detect_all(self, frame):

        """
        Detect both 2D and 3D pose landmarks.

        Input:
            frame: OpenCV BGR image

        Returns:
            {
                "pose_landmarks": 2D landmarks,
                "pose_world_landmarks": 3D world landmarks
            }
        """

        if self.detector is None:
            raise RuntimeError("PoseDetector is closed.")

        if frame is None:
            return self._empty_result()

        if not isinstance(frame, (type(cv2.UMat(1, 1, cv2.CV_8UC3)),)):
            # Continue with normal NumPy frames.
            pass

        if not hasattr(frame, "size") or frame.size == 0:
            return self._empty_result()

        if len(frame.shape) != 3 or frame.shape[2] != 3:
            raise ValueError(
                "Invalid frame. Expected a 3-channel BGR image."
            )

        # =====================================
        # CONVERT BGR TO RGB
        # =====================================

        rgb_frame = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb_frame
        )

        # =====================================
        # GENERATE INCREASING TIMESTAMP
        # =====================================

        timestamp_ms = time.monotonic_ns() // 1_000_000

        if timestamp_ms <= self.last_timestamp_ms:
            timestamp_ms = self.last_timestamp_ms + 1

        self.last_timestamp_ms = timestamp_ms

        # =====================================
        # RUN MEDIAPIPE DETECTION
        # =====================================

        results = self.detector.detect_for_video(
            mp_image,
            timestamp_ms
        )

        return {
            "pose_landmarks": results.pose_landmarks,
            "pose_world_landmarks": results.pose_world_landmarks
        }

    # =====================================
    # 3. EMPTY RESULT
    # =====================================

    @staticmethod
    def _empty_result():

        return {
            "pose_landmarks": None,
            "pose_world_landmarks": None
        }

    # =====================================
    # 4. DETECT 2D LANDMARKS
    # =====================================

    def detect(self, frame):

        detection = self.detect_all(frame)

        return detection["pose_landmarks"]

    # =====================================
    # 5. DETECT 3D WORLD LANDMARKS
    # =====================================

    def detect_world(self, frame):

        detection = self.detect_all(frame)

        return detection["pose_world_landmarks"]

    # =====================================
    # 6. CLOSE DETECTOR
    # =====================================

    def close(self):

        if self.detector is not None:

            self.detector.close()

            self.detector = None
