
import cv2

from app.vision.camera import Camera
from app.vision.pose_detector import PoseDetector


# =====================================
# 1. INITIALIZE COMPONENTS
# =====================================

camera = Camera()
detector = PoseDetector()


# =====================================
# 2. CHECK CAMERA
# =====================================

if not camera.is_available():
    print("Webcam not available!")

else:
    print("SafeStep AI: Human detection started!")
    print("Press Q to exit.")

    try:
        while True:

            frame = camera.get_frame()

            if frame is None:
                print("Failed to capture frame.")
                break

            # =====================================
            # 3. DETECT BODY LANDMARKS
            # =====================================

            detection = detector.detect_all(frame)

            landmarks = detection["pose_landmarks"]

            if landmarks:

                person = landmarks[0]

                for landmark in person:

                    # Check landmark visibility
                    if landmark.visibility < 0.4:
                        continue

                    x = int(landmark.x * frame.shape[1])
                    y = int(landmark.y * frame.shape[0])

                    cv2.circle(
                        frame,
                        (x, y),
                        4,
                        (0, 255, 0),
                        -1
                    )

                cv2.putText(
                    frame,
                    f"Landmarks: {len(person)}/33",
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

            # =====================================
            # 4. DISPLAY CAMERA
            # =====================================

            cv2.imshow(
                "SafeStep AI - Human Detection",
                frame
            )

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    finally:

        camera.release()
        detector.close()
        cv2.destroyAllWindows()
