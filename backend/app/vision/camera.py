
import cv2


class Camera:

    def __init__(self, camera_index=0):

        # =====================================
        # 1. INITIALIZE CAMERA
        # =====================================

        self.camera = cv2.VideoCapture(camera_index)

        # Set camera resolution
        self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

        # Reduce buffering for more recent frames
        self.camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    # =====================================
    # 2. CHECK CAMERA AVAILABILITY
    # =====================================

    def is_available(self):

        return self.camera.isOpened()

    # =====================================
    # 3. CAPTURE FRAME
    # =====================================

    def get_frame(self):

        if not self.camera.isOpened():
            return None

        success, frame = self.camera.read()

        if not success or frame is None:
            return None

        return frame

    # =====================================
    # 4. RELEASE CAMERA
    # =====================================

    def release(self):

        if self.camera is not None and self.camera.isOpened():
            self.camera.release()
