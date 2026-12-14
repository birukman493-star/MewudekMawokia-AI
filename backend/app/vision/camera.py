import cv2


class Camera:
    def __init__(self, camera_index=0):
        self.camera = cv2.VideoCapture(camera_index)

    def is_available(self):
        return self.camera.isOpened()

    def get_frame(self):
        success, frame = self.camera.read()

        if not success:
            return None

        return frame

    def release(self):
        if self.camera.isOpened():
            self.camera.release()
