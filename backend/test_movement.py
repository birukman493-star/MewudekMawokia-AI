
import cv2

from app.vision.camera import Camera
from app.vision.pose_detector import PoseDetector
from app.vision.movement_analyzer import MovementAnalyzer


# =====================================
# 1. INITIALIZE COMPONENTS
# =====================================

camera = Camera()
detector = PoseDetector()
analyzer = MovementAnalyzer()


# =====================================
# 2. DISPLAY HELPER
# =====================================

def display_text(frame, text, position, color=(255, 255, 255)):

    cv2.putText(
        frame,
        text,
        position,
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        color,
        2,
        cv2.LINE_AA
    )


# =====================================
# 3. START WEBCAM TESTING
# =====================================

try:

    if not camera.is_available():

        print("Webcam not available!")

    else:

        print("SafeStep AI: Integrated movement analysis started!")
        print("Press Q to stop testing.")

        while True:

            # =====================================
            # 4. CAPTURE FRAME
            # =====================================

            frame = camera.get_frame()

            if frame is None:

                print("Failed to capture frame.")
                break

            # Convert BGR to RGB

            rgb_frame = cv2.cvtColor(
                frame,
                cv2.COLOR_BGR2RGB
            )

            # =====================================
            # 5. DETECT 2D AND 3D LANDMARKS
            # =====================================

            detection = detector.detect_all(rgb_frame)

            pose_landmarks = detection["pose_landmarks"]
            world_landmarks = detection["pose_world_landmarks"]

            # =====================================
            # 6. CHECK HUMAN DETECTION
            # =====================================

            if pose_landmarks:

                # Get the first detected person

                person_2d = pose_landmarks[0]

                # =====================================
                # 7. DRAW BODY LANDMARKS
                # =====================================

                for landmark in person_2d:

                    x = int(
                        landmark.x * frame.shape[1]
                    )

                    y = int(
                        landmark.y * frame.shape[0]
                    )

                    cv2.circle(
                        frame,
                        (x, y),
                        3,
                        (0, 255, 0),
                        -1
                    )

                # =====================================
                # 8. KNEE ANALYSIS (2D)
                # =====================================

                knee_data = analyzer.analyze_knee(
                    person_2d
                )

                left_knee = knee_data["left_knee_angle"]
                right_knee = knee_data["right_knee_angle"]

                # =====================================
                # 9. HIP ANALYSIS (2D)
                # =====================================

                hip_data = analyzer.analyze_hip(
                    person_2d
                )

                left_hip = hip_data["left_hip_angle"]
                right_hip = hip_data["right_hip_angle"]

                # =====================================
                # 10. POSTURE DETECTION (3D)
                # =====================================

                if world_landmarks:

                    person_3d = world_landmarks[0]

                    posture_data = analyzer.detect_standing(
                        person_3d
                    )

                    posture = posture_data["movement"]

                else:

                    posture = "3D landmarks unavailable"

                # =====================================
                # 11. WALKING DETECTION (2D)
                # =====================================

                walking_data = analyzer.analyze_walking(
                    person_2d
                )

                walking_direction = walking_data[
                    "walking_direction"
                ]

                is_walking = walking_data["is_walking"]

                walking_status = (
                    "Walking" if is_walking
                    else "Not Walking"
                )

                # =====================================
                # 12. DISPLAY RESULTS
                # =====================================

                display_text(
                    frame,
                    "Human: Detected",
                    (20, 30),
                    (0, 255, 0)
                )

                display_text(
                    frame,
                    f"Posture: {posture}",
                    (20, 65),
                    (255, 255, 0)
                )

                display_text(
                    frame,
                    f"Movement: {walking_status}",
                    (20, 100),
                    (0, 255, 0) if is_walking else (0, 165, 255)
                )

                display_text(
                    frame,
                    f"Direction: {walking_direction}",
                    (20, 135),
                    (255, 255, 255)
                )

                display_text(
                    frame,
                    f"Left Knee: {left_knee} deg",
                    (20, 180),
                    (0, 255, 0)
                )

                display_text(
                    frame,
                    f"Right Knee: {right_knee} deg",
                    (20, 215),
                    (0, 255, 0)
                )

                display_text(
                    frame,
                    f"Left Hip: {left_hip} deg",
                    (20, 250),
                    (255, 0, 0)
                )

                display_text(
                    frame,
                    f"Right Hip: {right_hip} deg",
                    (20, 285),
                    (255, 0, 0)
                )

                display_text(
                    frame,
                    f"Movement Score: {walking_data['movement_score']}",
                    (20, 320),
                    (255, 255, 255)
                )

            else:

                # No human detected

                analyzer.analyze_walking(None)

                display_text(
                    frame,
                    "No human detected",
                    (20, 40),
                    (0, 0, 255)
                )

            # =====================================
            # 13. SHOW WEBCAM
            # =====================================

            cv2.imshow(
                "SafeStep AI - Integrated Movement Analysis",
                frame
            )

            # Press Q to exit

            if cv2.waitKey(1) & 0xFF == ord("q"):

                break

finally:

    # =====================================
    # 14. RELEASE RESOURCES
    # =====================================

    camera.release()
    detector.close()
    cv2.destroyAllWindows()

    print("SafeStep AI webcam testing stopped.")
