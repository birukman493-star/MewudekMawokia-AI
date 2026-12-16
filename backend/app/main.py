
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
# 2. POSE CONNECTIONS
# =====================================

POSE_CONNECTIONS = [

    # Face
    (0, 1), (1, 2), (2, 3), (3, 7),
    (0, 4), (4, 5), (5, 6), (6, 8),

    # Shoulders and arms
    (11, 12),
    (11, 13), (13, 15),
    (12, 14), (14, 16),

    # Hands
    (15, 17), (15, 19), (15, 21),
    (16, 18), (16, 20), (16, 22),

    # Torso
    (11, 23),
    (12, 24),
    (23, 24),

    # Left leg
    (23, 25),
    (25, 27),
    (27, 29),
    (29, 31),
    (27, 31),

    # Right leg
    (24, 26),
    (26, 28),
    (28, 30),
    (30, 32),
    (28, 32)
]


# =====================================
# 3. DISPLAY HELPER
# =====================================

def display_text(
    frame,
    text,
    position,
    color=(255, 255, 255),
    scale=0.65,
    thickness=2
):

    cv2.putText(
        frame,
        text,
        position,
        cv2.FONT_HERSHEY_SIMPLEX,
        scale,
        color,
        thickness,
        cv2.LINE_AA
    )


# =====================================
# 4. DRAW POSE LANDMARKS
# =====================================

def draw_pose(frame, landmarks):

    if landmarks is None:
        return frame

    height, width = frame.shape[:2]

    visible_points = {}

    # =====================================
    # 4.1 COLLECT AVAILABLE LANDMARKS
    # =====================================

    for index, landmark in enumerate(landmarks):

        visibility = getattr(
            landmark,
            "visibility",
            1.0
        )

        if visibility is None or visibility < 0.15:
            continue

        x = int(landmark.x * width)
        y = int(landmark.y * height)

        if not (0 <= x < width and 0 <= y < height):
            continue

        visible_points[index] = (x, y)

    # =====================================
    # 4.2 DRAW BLUE CONNECTIONS
    # =====================================

    for start, end in POSE_CONNECTIONS:

        if start not in visible_points:
            continue

        if end not in visible_points:
            continue

        cv2.line(
            frame,
            visible_points[start],
            visible_points[end],
            (255, 0, 0),
            2,
            cv2.LINE_AA
        )

    # =====================================
    # 4.3 DRAW GREEN LANDMARK DOTS
    # =====================================

    for x, y in visible_points.values():

        cv2.circle(
            frame,
            (x, y),
            7,
            (255, 255, 255),
            -1,
            cv2.LINE_AA
        )

        cv2.circle(
            frame,
            (x, y),
            5,
            (0, 255, 0),
            -1,
            cv2.LINE_AA
        )

    return frame


# =====================================
# 5. LANDMARK VALIDATION
# =====================================

def valid_pose(landmarks):

    if landmarks is None or len(landmarks) < 29:
        return False

    required = [
        11, 12,
        23, 24,
        25, 26,
        27, 28
    ]

    for index in required:

        visibility = getattr(
            landmarks[index],
            "visibility",
            1.0
        )

        if visibility is None or visibility < 0.25:
            return False

    return True


# =====================================
# 6. DISPLAY ANALYSIS
# =====================================

def display_analysis(
    frame,
    posture_data,
    walking_data,
    knee_data,
    hip_data,
    trunk_data,
    rotation_data
):

    # =====================================
    # POSTURE
    # =====================================

    posture = posture_data["movement"]

    display_text(
        frame,
        f"Posture: {posture}",
        (20, 35),
        (0, 255, 255)
    )

    # =====================================
    # ACTIVITY
    # =====================================

    activity = walking_data["activity"]

    display_text(
        frame,
        f"Activity: {activity}",
        (20, 70),
        (0, 255, 0)
    )

    # =====================================
    # MOVEMENT DIRECTION
    # =====================================

    direction = walking_data["walking_direction"]

    display_text(
        frame,
        f"Direction: {direction}",
        (20, 105),
        (255, 255, 0)
    )

    # =====================================
    # MOVEMENT SCORE
    # =====================================

    score = walking_data["movement_score"]

    display_text(
        frame,
        f"Movement Score: {score}",
        (20, 140),
        (255, 255, 255)
    )

    # =====================================
    # KNEE ANGLES
    # =====================================

    display_text(
        frame,
        f"2D Left Knee: {knee_data['left_knee_angle']}",
        (20, 190)
    )

    display_text(
        frame,
        f"2D Right Knee: {knee_data['right_knee_angle']}",
        (20, 220)
    )

    # =====================================
    # HIP ANGLES
    # =====================================

    display_text(
        frame,
        f"2D Left Hip: {hip_data['left_hip_angle']}",
        (20, 255)
    )

    display_text(
        frame,
        f"2D Right Hip: {hip_data['right_hip_angle']}",
        (20, 285)
    )

    # =====================================
    # TRUNK ANALYSIS
    # =====================================

    display_text(
        frame,
        f"Trunk Inclination: {trunk_data['trunk_inclination_3d']}",
        (20, 325)
    )

    display_text(
        frame,
        f"Forward/Backward: {trunk_data['forward_backward_angle']}",
        (20, 355)
    )

    display_text(
        frame,
        f"Left/Right: {trunk_data['left_right_angle']}",
        (20, 385)
    )

    # =====================================
    # BODY ROTATION
    # =====================================

    display_text(
        frame,
        f"Body Rotation: {rotation_data['rotation_difference']}",
        (20, 425)
    )

    # =====================================
    # WALKING DIAGNOSTICS
    # =====================================

    display_text(
        frame,
        f"Left Foot Lift: {walking_data['left_foot_lift']}",
        (20, 465),
        (200, 255, 200),
        0.5
    )

    display_text(
        frame,
        f"Right Foot Lift: {walking_data['right_foot_lift']}",
        (20, 490),
        (200, 255, 200),
        0.5
    )

    display_text(
        frame,
        f"Alternations: {walking_data['alternating_steps']}",
        (20, 515),
        (200, 255, 200),
        0.5
    )

    return frame


# =====================================
# 7. CHECK CAMERA
# =====================================

if not camera.is_available():

    print("Webcam not available!")

else:

    print("SafeStep AI: Movement monitoring started!")
    print("------------------------------------------")
    print("Green dots: Body landmarks")
    print("Blue lines: Skeleton connections")
    print("Posture: Standing / Sitting / Other")
    print("Activity: Stationary / Walking / Walking in Place")
    print("Direction: Forward / Backward / Left / Right / In Place")
    print("Press Q to exit.")
    print("------------------------------------------")

    frame_count = 0

    try:

        while True:

            frame = camera.get_frame()

            if frame is None:

                print("Failed to capture frame.")
                break

            frame_count += 1

            # =====================================
            # 8. DETECT BODY LANDMARKS
            # =====================================

            detection = detector.detect_all(frame)

            landmarks_list = detection["pose_landmarks"]

            world_landmarks_list = detection[
                "pose_world_landmarks"
            ]

            # =====================================
            # 9. CHECK HUMAN DETECTION
            # =====================================

            if landmarks_list and world_landmarks_list:

                person = landmarks_list[0]
                person_3d = world_landmarks_list[0]

                # =====================================
                # 10. DRAW SKELETON
                # =====================================

                frame = draw_pose(
                    frame,
                    person
                )

                # =====================================
                # 11. VALIDATE LANDMARKS
                # =====================================

                if (
                    valid_pose(person)
                    and valid_pose(person_3d)
                ):

                    # =====================================
                    # 12. POSTURE ANALYSIS
                    # =====================================

                    posture_data = analyzer.detect_standing(
                        person_3d
                    )

                    # =====================================
                    # 13. 2D KNEE ANALYSIS
                    # =====================================

                    knee_data = analyzer.analyze_knee(
                        person
                    )

                    # =====================================
                    # 14. 2D HIP ANALYSIS
                    # =====================================

                    hip_data = analyzer.analyze_hip(
                        person
                    )

                    # =====================================
                    # 15. 3D KNEE ANALYSIS
                    # =====================================

                    knee_3d_data = analyzer.analyze_knee_3d(
                        person_3d
                    )

                    # =====================================
                    # 16. 3D HIP ANALYSIS
                    # =====================================

                    hip_3d_data = analyzer.analyze_hip_3d(
                        person_3d
                    )

                    # =====================================
                    # 17. TRUNK ANALYSIS
                    # =====================================

                    trunk_data = analyzer.analyze_trunk_inclination(
                        person_3d
                    )

                    # =====================================
                    # 18. TRUNK DIRECTION
                    # =====================================

                    trunk_direction = analyzer.analyze_trunk_direction(
                        person_3d
                    )

                    # =====================================
                    # 19. BODY ROTATION
                    # =====================================

                    rotation_data = analyzer.analyze_body_rotation(
                        person_3d
                    )

                    # =====================================
                    # 20. WALKING ANALYSIS
                    # =====================================

                    walking_data = analyzer.analyze_walking(
                        person
                    )

                    # =====================================
                    # 21. DISPLAY ANALYSIS
                    # =====================================

                    frame = display_analysis(
                        frame,
                        posture_data,
                        walking_data,
                        knee_data,
                        hip_data,
                        trunk_data,
                        rotation_data
                    )

                    # =====================================
                    # 22. TERMINAL OUTPUT
                    # =====================================

                    if frame_count % 15 == 0:

                        print(
                            f"Posture: {posture_data['movement']} | "
                            f"Activity: {walking_data['activity']} | "
                            f"Direction: {walking_data['walking_direction']} | "
                            f"Score: {walking_data['movement_score']}"
                        )

                else:

                    display_text(
                        frame,
                        "Body landmarks not sufficiently visible",
                        (20, 35),
                        (0, 165, 255)
                    )

            else:

                display_text(
                    frame,
                    "No human detected",
                    (20, 35),
                    (0, 0, 255)
                )

            # =====================================
            # 23. DISPLAY CAMERA
            # =====================================

            cv2.imshow(
                "SafeStep AI - Movement Monitoring",
                frame
            )

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    except KeyboardInterrupt:

        print("\nSafeStep AI stopped.")

    finally:

        # =====================================
        # 24. RELEASE RESOURCES
        # =====================================

        camera.release()
        detector.close()
        cv2.destroyAllWindows()

        print("Camera and detector resources released.")
