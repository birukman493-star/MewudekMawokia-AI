
import cv2

from app.vision.camera import Camera
from app.vision.pose_detector import PoseDetector
from app.vision.movement_analyzer import MovementAnalyzer


camera = Camera()
detector = PoseDetector()
analyzer = MovementAnalyzer()

if not camera.is_available():
    print("Webcam not available!")
else:
    print("SafeStep AI: Movement analysis started!")

    while True:
        frame = camera.get_frame()

        if frame is None:
            print("Failed to capture frame.")
            break

        rgb_frame = cv2.cvtColor(
            frame, cv2.COLOR_BGR2RGB
        )

        landmarks = detector.detect(rgb_frame)

        if landmarks:
            person = landmarks[0]

            angles = analyzer.analyze_knee(person)
            hip_angles = analyzer.analyze_hip(person)

            left_angle = angles["left_knee_angle"]
            right_angle = angles["right_knee_angle"]

            left_hip = hip_angles["left_hip_angle"]
            right_hip = hip_angles["right_hip_angle"]

            # Display knee angles
            cv2.putText(
                frame,
                f"Left Knee: {left_angle} degrees",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 0),
                2
            )

            cv2.putText(
                frame,
                f"Right Knee: {right_angle} degrees",
                (20, 75),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 0),
                2
            )

            # Display hip angles
            cv2.putText(
                frame,
                f"Left Hip: {left_hip} degrees",
                (20, 110),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 0, 0),
                2
            )

            cv2.putText(
                frame,
                f"Right Hip: {right_hip} degrees",
                (20, 145),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 0, 0),
                2
            )

            # Draw body landmarks
            for landmark in person:
                x = int(landmark.x * frame.shape[1])
                y = int(landmark.y * frame.shape[0])

                cv2.circle(
                    frame, (x, y), 3, (0, 255, 0), -1
                )

        cv2.imshow(
            "SafeStep AI - Movement Analysis", frame
        )

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

camera.release()
detector.close()
cv2.destroyAllWindows()
