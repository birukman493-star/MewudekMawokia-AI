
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
            num_poses=1,
            min_pose_detection_confidence=0.4,
            min_pose_presence_confidence=0.4,
            min_tracking_confidence=0.4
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
        Detect both 2D and 3D pose landmarks
        using one detection operation.
        """

        # Convert OpenCV BGR frame to RGB
        rgb_frame = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb_frame
        )

        # Generate increasing timestamp
        timestamp_ms = time.monotonic_ns() // 1_000_000

        if timestamp_ms <= self.last_timestamp_ms:
            timestamp_ms = self.last_timestamp_ms + 1

        self.last_timestamp_ms = timestamp_ms

        # Run video-based detection
        results = self.detector.detect_for_video(
            mp_image,
            timestamp_ms
        )

        return {
            "pose_landmarks": results.pose_landmarks,
            "pose_world_landmarks": results.pose_world_landmarks
        }

    # =====================================
    # 3. DETECT 2D LANDMARKS
    # =====================================

    def detect(self, frame):

        """
        Return image landmarks (2D).
        """

        return self.detect_all(frame)["pose_landmarks"]

    # =====================================
    # 4. DETECT 3D WORLD LANDMARKS
    # =====================================

    def detect_world(self, frame):

        """
        Return world landmarks (3D).
        """

        return self.detect_all(frame)["pose_world_landmarks"]

    # =====================================
    # 5. CLOSE DETECTOR
    # =====================================

    def close(self):

        """
        Release MediaPipe resources.
        """

        if self.detector:
            self.detector.close()
            self.detector = None
