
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

def display_text(
    frame,
    text,
    position,
    color=(255, 255, 255),
    scale=0.6
):
    cv2.putText(
        frame,
        str(text),
        position,
        cv2.FONT_HERSHEY_SIMPLEX,
        scale,
        color,
        2,
        cv2.LINE_AA
    )


# =====================================
# 3. SAFE VALUE FORMATTER
# =====================================

def format_value(value, decimals=2):

    if value is None:
        return "Unavailable"

    if isinstance(value, (int, float)):
        return f"{value:.{decimals}f}"

    return str(value)


# =====================================
# 4. SAFE LANDMARK VALIDATION
# =====================================

def valid_pose(landmarks):

    if landmarks is None or len(landmarks) < 29:
        return False

    required = [11, 12, 23, 24, 25, 26, 27, 28]

    for index in required:

        visibility = getattr(
            landmarks[index],
            "visibility",
            1.0
        )

        if visibility is None or visibility < 0.4:
            return False

    return True


# =====================================
# 5. START WEBCAM TESTING
# =====================================

frame_count = 0

try:

    if not camera.is_available():

        print("Webcam not available!")

    else:

        print("SafeStep AI: Integrated movement analysis started!")
        print("2D and 3D pose analysis enabled.")
        print("Posture detection enabled.")
        print("Walking and direction detection enabled.")
        print("Press Q to stop testing.")

        while True:

            frame_count += 1

            # =====================================
            # 6. CAPTURE FRAME
            # =====================================

            frame = camera.get_frame()

            if frame is None:

                print("Failed to capture frame.")
                break

            height, width = frame.shape[:2]

            # =====================================
            # 7. DETECT 2D AND 3D LANDMARKS
            # =====================================

            # IMPORTANT:
            # detect_all() performs BGR-to-RGB conversion internally.
            # Pass the original OpenCV BGR frame.

            detection = detector.detect_all(frame)

            pose_landmarks = detection["pose_landmarks"]

            world_landmarks = detection["pose_world_landmarks"]

            # =====================================
            # 8. CHECK HUMAN DETECTION
            # =====================================

            if pose_landmarks:

                person_2d = pose_landmarks[0]

                person_3d = (
                    world_landmarks[0]
                    if world_landmarks
                    else None
                )

                # =====================================
                # 9. VALIDATE LANDMARKS
                # =====================================

                if not valid_pose(person_2d):

                    analyzer.reset_walking_history()

                    display_text(
                        frame,
                        "Body landmarks unavailable",
                        (20, 40),
                        (0, 165, 255)
                    )

                    cv2.imshow(
                        "SafeStep AI - Integrated Movement Analysis",
                        frame
                    )

                    if cv2.waitKey(1) & 0xFF == ord("q"):
                        break

                    continue

                # =====================================
                # 10. DRAW BODY LANDMARKS
                # =====================================

                for landmark in person_2d:

                    x = int(landmark.x * width)
                    y = int(landmark.y * height)

                    visibility = getattr(
                        landmark,
                        "visibility",
                        1.0
                    )

                    if (
                        0 <= x < width
                        and 0 <= y < height
                        and visibility is not None
                        and visibility > 0.35
                    ):

                        cv2.circle(
                            frame,
                            (x, y),
                            3,
                            (0, 255, 0),
                            -1
                        )

                # =====================================
                # 11. 2D KNEE ANALYSIS
                # =====================================

                knee_data = analyzer.analyze_knee(person_2d)

                left_knee_2d = knee_data["left_knee_angle"]
                right_knee_2d = knee_data["right_knee_angle"]

                # =====================================
                # 12. 2D HIP ANALYSIS
                # =====================================

                hip_data = analyzer.analyze_hip(person_2d)

                left_hip_2d = hip_data["left_hip_angle"]
                right_hip_2d = hip_data["right_hip_angle"]

                # =====================================
                # 13. INITIALIZE 3D RESULTS
                # =====================================

                left_knee_3d = None
                right_knee_3d = None

                hip_3d_data = None

                trunk_inclination = None
                trunk_direction = None

                body_rotation = None

                posture = "3D landmarks unavailable"

                # =====================================
                # 14. 3D ANALYSIS
                # =====================================

                if person_3d is not None and valid_pose(person_3d):

                    left_knee_3d = analyzer.calculate_angle_3d(
                        person_3d[23],
                        person_3d[25],
                        person_3d[27]
                    )

                    right_knee_3d = analyzer.calculate_angle_3d(
                        person_3d[24],
                        person_3d[26],
                        person_3d[28]
                    )

                    # 3D HIP ANALYSIS

                    hip_3d_data = analyzer.analyze_hip_3d(
                        person_3d
                    )

                    # TRUNK INCLINATION

                    trunk_inclination = analyzer.analyze_trunk_inclination(
                        person_3d
                    )

                    # TRUNK DIRECTION

                    trunk_direction = analyzer.analyze_trunk_direction(
                        person_3d
                    )

                    # BODY ROTATION

                    body_rotation = analyzer.analyze_body_rotation(
                        person_3d
                    )

                    # POSTURE DETECTION

                    posture_data = analyzer.detect_standing(
                        person_3d
                    )

                    posture = posture_data["movement"]

                else:

                    # Avoid keeping an outdated posture state.

                    analyzer.current_movement = "Other"
                    analyzer.candidate_state = None
                    analyzer.candidate_since = None
                    analyzer.angle_history.clear()

                # =====================================
                # 15. WALKING ANALYSIS
                # =====================================

                if posture == "Sitting":

                    analyzer.reset_walking_history()

                    walking_data = analyzer.empty_walking_result(
                        "Stationary"
                    )

                else:

                    # Walking analysis uses 2D landmarks.

                    walking_data = analyzer.analyze_walking(
                        person_2d
                    )

                walking_direction = walking_data["walking_direction"]

                is_walking = walking_data["is_walking"]

                walking_status = (
                    "Walking"
                    if is_walking
                    else "Not Walking"
                )

                # =====================================
                # 16. PREPARE 3D DISPLAY VALUES
                # =====================================

                trunk_angle_value = None
                trunk_forward_value = None
                trunk_side_value = None

                rotation_difference_value = None

                left_hip_3d = None
                right_hip_3d = None

                if hip_3d_data is not None:

                    left_hip_3d = hip_3d_data[
                        "left_hip_angle_3d"
                    ]

                    right_hip_3d = hip_3d_data[
                        "right_hip_angle_3d"
                    ]

                if trunk_inclination is not None:

                    trunk_angle_value = trunk_inclination[
                        "trunk_inclination_3d"
                    ]

                    trunk_forward_value = trunk_inclination[
                        "forward_backward_angle"
                    ]

                    trunk_side_value = trunk_inclination[
                        "left_right_angle"
                    ]

                if body_rotation is not None:

                    rotation_difference_value = body_rotation[
                        "rotation_difference"
                    ]

                # =====================================
                # 17. DISPLAY HUMAN AND POSTURE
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

                # =====================================
                # 18. DISPLAY 2D RESULTS
                # =====================================

                display_text(
                    frame,
                    f"Left Knee 2D: {format_value(left_knee_2d, 1)} deg",
                    (20, 175),
                    (0, 255, 0)
                )

                display_text(
                    frame,
                    f"Right Knee 2D: {format_value(right_knee_2d, 1)} deg",
                    (20, 205),
                    (0, 255, 0)
                )

                display_text(
                    frame,
                    f"Left Hip 2D: {format_value(left_hip_2d, 1)} deg",
                    (20, 235),
                    (255, 0, 0)
                )

                display_text(
                    frame,
                    f"Right Hip 2D: {format_value(right_hip_2d, 1)} deg",
                    (20, 265),
                    (255, 0, 0)
                )

                # =====================================
                # 19. DISPLAY WALKING MEASUREMENTS
                # =====================================

                display_text(
                    frame,
                    f"Movement Score: {format_value(walking_data['movement_score'])}",
                    (20, 305)
                )

                display_text(
                    frame,
                    f"Alternating Steps: {walking_data['alternating_steps']}",
                    (20, 335)
                )

                display_text(
                    frame,
                    f"Left Leg Movement: {format_value(walking_data['left_leg_movement'], 3)}",
                    (20, 365)
                )

                display_text(
                    frame,
                    f"Right Leg Movement: {format_value(walking_data['right_leg_movement'], 3)}",
                    (20, 395)
                )

                # =====================================
                # 20. DISPLAY 3D RESULTS
                # =====================================

                if person_3d is not None and valid_pose(person_3d):

                    display_text(
                        frame,
                        f"Left Knee 3D: {format_value(left_knee_3d, 1)} deg",
                        (20, 435),
                        (255, 255, 0)
                    )

                    display_text(
                        frame,
                        f"Right Knee 3D: {format_value(right_knee_3d, 1)} deg",
                        (20, 465),
                        (255, 255, 0)
                    )

                    display_text(
                        frame,
                        f"Left Hip 3D: {format_value(left_hip_3d, 1)} deg",
                        (20, 495),
                        (255, 0, 255)
                    )

                    display_text(
                        frame,
                        f"Right Hip 3D: {format_value(right_hip_3d, 1)} deg",
                        (20, 525),
                        (255, 0, 255)
                    )

                    display_text(
                        frame,
                        f"Trunk Inclination: {format_value(trunk_angle_value)} deg",
                        (20, 555)
                    )

                    display_text(
                        frame,
                        f"Trunk Forward/Back: {format_value(trunk_forward_value)} deg",
                        (20, 585)
                    )

                    display_text(
                        frame,
                        f"Trunk Left/Right: {format_value(trunk_side_value)} deg",
                        (20, 615)
                    )

                    display_text(
                        frame,
                        f"Rotation Difference: {format_value(rotation_difference_value)} deg",
                        (20, 645)
                    )

                # =====================================
                # 21. TERMINAL OUTPUT
                # =====================================

                if frame_count % 15 == 0:

                    print("\n========== SAFESTEP AI ==========")

                    print("Frame:", frame_count)
                    print("Posture:", posture)
                    print("Walking:", walking_status)
                    print("Direction:", walking_direction)

                    print(
                        "Movement Score:",
                        walking_data["movement_score"]
                    )

                    print(
                        "Left Leg Movement:",
                        walking_data["left_leg_movement"]
                    )

                    print(
                        "Right Leg Movement:",
                        walking_data["right_leg_movement"]
                    )

                    print(
                        "Left Knee Change:",
                        walking_data["left_knee_change"]
                    )

                    print(
                        "Right Knee Change:",
                        walking_data["right_knee_change"]
                    )

                    print(
                        "Alternating Steps:",
                        walking_data["alternating_steps"]
                    )

                    print(
                        "Horizontal Change:",
                        walking_data["horizontal_change"]
                    )

                    print(
                        "Body Scale Change:",
                        walking_data["body_scale_change"]
                    )

                    print(
                        "Depth Change:",
                        walking_data["depth_change"]
                    )

                    if person_3d is not None and valid_pose(person_3d):

                        print("Left Knee 3D:", left_knee_3d)
                        print("Right Knee 3D:", right_knee_3d)
                        print("Hip 3D:", hip_3d_data)
                        print("Trunk Inclination:", trunk_inclination)
                        print("Trunk Direction:", trunk_direction)
                        print("Body Rotation:", body_rotation)

                    print("=================================")

            else:

                # =====================================
                # 22. NO HUMAN DETECTED
                # =====================================

                analyzer.reset_walking_history()

                analyzer.angle_history.clear()

                analyzer.current_movement = "Other"
                analyzer.candidate_state = None
                analyzer.candidate_since = None

                display_text(
                    frame,
                    "No human detected",
                    (20, 40),
                    (0, 0, 255)
                )

            # =====================================
            # 23. SHOW WEBCAM
            # =====================================

            cv2.imshow(
                "SafeStep AI - Integrated Movement Analysis",
                frame
            )

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

finally:

    # =====================================
    # 24. RELEASE RESOURCES
    # =====================================

    camera.release()

    detector.close()

    cv2.destroyAllWindows()

    print("SafeStep AI webcam testing stopped.")
