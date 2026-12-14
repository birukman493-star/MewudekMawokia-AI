
import cv2
from app.vision.camera import Camera

camera = Camera()

if not camera.is_available():
    print("Webcam not available!")
else:
    print("Webcam connected successfully!")

    while True:
        frame = camera.get_frame()

        if frame is None:
            print("Failed to capture frame.")
            break

        cv2.imshow("SafeStep AI - Webcam Test", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

camera.release()
cv2.destroyAllWindows()
