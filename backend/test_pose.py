
import cv2

from app.vision.camera import Camera
from app.vision.pose_detector import PoseDetector


camera = Camera()
detector = PoseDetector()

if not camera.is_available():
    print("Webcam not available!")
else:
    print("SafeStep AI: Human detection started!")

    while True:
        frame = camera.get_frame()

        if frame is None:
            print("Failed to capture frame.")
            break

        # Convert BGR to RGB
        rgb_frame = cv2.cvtColor(
            frame, cv2.COLOR_BGR2RGB
        )

        # Detect human body landmarks
        landmarks = detector.detect(rgb_frame)

        if landmarks:
            person = landmarks[0]

            for landmark in person:
                x = int(landmark.x * frame.shape[1])
                y = int(landmark.y * frame.shape[0])

                cv2.circle(
                    frame, (x, y), 4, (0, 255, 0), -1
                )

            cv2.putText(
                frame,
                f"Landmarks: {len(person)}",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 255, 0),
                2
            )
        else:
            cv2.putText(
                frame,
                "No human detected",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 0, 255),
                2
            )

        cv2.imshow("SafeStep AI - Human Detection", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

camera.release()
detector.close()
cv2.destroyAllWindows()
