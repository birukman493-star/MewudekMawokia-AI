
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision


class PoseDetector:
    def __init__(self):
        model_path = "app/vision/models/pose_landmarker_lite.task"

        base_options = python.BaseOptions(
            model_asset_path=model_path
        )

        options = vision.PoseLandmarkerOptions(
            base_options=base_options,
            running_mode=vision.RunningMode.IMAGE,
            num_poses=1
        )

        self.detector = vision.PoseLandmarker.create_from_options(
            options
        )

    def detect(self, frame):
        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=frame
        )

        results = self.detector.detect(mp_image)

        return results.pose_landmarks


       
    def detect_world(self, frame):
        """
        Detect human body landmarks in 3D world coordinates.
        """

        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=frame
        )

        results = self.detector.detect(mp_image)

        return results.pose_world_landmarks

    def close(self):
        self.detector.close()
