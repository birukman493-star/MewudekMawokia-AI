
import cv2

from app.vision.camera import Camera
from app.vision.pose_detector import PoseDetector
from app.vision.movement_analyzer import MovementAnalyzer


# =========================================
# MEDIAPIPE BODY SKELETON CONNECTIONS
# =========================================

POSE_CONNECTIONS = [
    # Face
    (0, 1), (1, 2), (2, 3), (3, 7),
    (0, 4), (4, 5), (5, 6), (6, 8),

    # Shoulders and upper body
    (11, 12),
    (11, 13), (13, 15),
    (12, 14), (14, 16),
    (11, 23), (12, 24),
    (23, 24),

    # Left leg
    (23, 25), (25, 27),
    (27, 29), (29, 31),
    (27, 31),

    # Right leg
    (24, 26), (26, 28),
    (28, 30), (30, 32),
    (28, 32),

    # Left arm and hand
    (15, 17), (15, 19), (15, 21),
    (17, 19),

    # Right arm and hand
    (16, 18), (16, 20), (16, 22),
    (18, 20)
]


# =========================================
# INITIALIZE COMPONENTS
# =========================================

camera = Camera()
detector = PoseDetector()
analyzer = MovementAnalyzer()

frame_count = 0
visibility_threshold = 0.5

print("SafeStep AI - Complete 3D Movement Analysis")


try:

    if not camera.is_available():

        print("Webcam not available!")

    else:

        while True:

            frame = camera.get_frame()

            if frame is None:
                break

            rgb_frame = cv2.cvtColor(
                frame,
                cv2.COLOR_BGR2RGB
            )

            # Detect 2D and 3D landmarks
            landmarks = detector.detect(rgb_frame)
            world_landmarks = detector.detect_world(rgb_frame)

            height, width, _ = frame.shape

            if landmarks and world_landmarks:

                person = landmarks[0]
                world = world_landmarks[0]

                # =================================
                # DRAW CONNECTED BODY SKELETON
                # =================================

                for start_idx, end_idx in POSE_CONNECTIONS:

                    start = person[start_idx]
                    end = person[end_idx]

                    start_visibility = getattr(
                        start, "visibility", 1.0
                    )

                    end_visibility = getattr(
                        end, "visibility", 1.0
                    )

                    if (
                        start_visibility is not None
                        and end_visibility is not None
                        and start_visibility >= visibility_threshold
                        and end_visibility >= visibility_threshold
                    ):

                        x1 = int(start.x * width)
                        y1 = int(start.y * height)

                        x2 = int(end.x * width)
                        y2 = int(end.y * height)

                        cv2.line(
                            frame,
                            (x1, y1),
                            (x2, y2),
                            (255, 0, 0),
                            3
                        )

                # =================================
                # DRAW VISIBLE BODY JOINTS
                # =================================

                for point in person:

                    visibility = getattr(
                        point, "visibility", 1.0
                    )

                    if (
                        visibility is not None
                        and visibility >= visibility_threshold
                    ):

                        x = int(point.x * width)
                        y = int(point.y * height)

                        cv2.circle(
                            frame,
                            (x, y),
                            5,
                            (0, 255, 0),
                            -1
                        )

                # =================================
                # 3D KNEE ANGLES
                # =================================

                left_knee = analyzer.calculate_angle_3d(
                    world[23], world[25], world[27]
                )

                right_knee = analyzer.calculate_angle_3d(
                    world[24], world[26], world[28]
                )

                # =================================
                # 3D HIP ANGLES
                # =================================

                hip_results = analyzer.analyze_hip_3d(world)

                left_hip = hip_results[
                    "left_hip_angle_3d"
                ]

                right_hip = hip_results[
                    "right_hip_angle_3d"
                ]

                # =================================
                # TRUNK INCLINATION
                # =================================

                trunk_results = analyzer.analyze_trunk_inclination(
                    world
                )

                trunk = trunk_results[
                    "trunk_inclination_3d"
                ]

                # =================================
                # TRUNK DIRECTION
                # =================================

                direction_results = analyzer.analyze_trunk_direction(
                    world
                )

                forward_backward = direction_results[
                    "forward_backward_angle"
                ]

                left_right = direction_results[
                    "left_right_angle"
                ]

                # =================================
                # BODY ROTATION
                # =================================

                rotation_results = analyzer.analyze_body_rotation(
                    world
                )

                shoulder_rotation = rotation_results[
                    "shoulder_rotation"
                ]

                hip_rotation = rotation_results[
                    "hip_rotation"
                ]

                rotation_difference = rotation_results[
                    "rotation_difference"
                ]

                # =================================
                # STANDING / SITTING DETECTION
                # =================================

                standing_results = analyzer.detect_standing(world)

                movement = standing_results["movement"]

                # =================================
                # WALKING DETECTION
                # =================================

                if movement == "Sitting":

                    walking_results = analyzer.empty_walking_result(
                        "Stationary"
                    )

                else:

                    walking_results = analyzer.analyze_walking(person)

                walking_direction = walking_results[
                    "walking_direction"
                ]

                is_walking = walking_results["is_walking"]

                # =================================
                # DISPLAY MEASUREMENTS
                # =================================

                measurements = [
                    f"Posture: {movement}",
                    f"Walking: {'Yes' if is_walking else 'No'}",
                    f"Direction: {walking_direction}",
                    f"Movement Score: {walking_results['movement_score']}",
                    f"Left Leg Movement: {walking_results['left_leg_movement']}",
                    f"Right Leg Movement: {walking_results['right_leg_movement']}",
                    f"Alternating Steps: {walking_results['alternating_steps']}",
                    f"Left Knee: {left_knee:.1f}",
                    f"Right Knee: {right_knee:.1f}",
                    f"Left Hip: {left_hip:.1f}",
                    f"Right Hip: {right_hip:.1f}",
                    f"Trunk Inclination: {trunk:.1f}",
                    f"Forward/Backward Lean: {forward_backward:.1f}",
                    f"Left/Right Lean: {left_right:.1f}",
                    f"Shoulder Rotation: {shoulder_rotation:.1f}",
                    f"Hip Rotation: {hip_rotation:.1f}",
                    f"Rotation Difference: {rotation_difference:.1f}"
                ]

                for i, measurement in enumerate(measurements):

                    cv2.putText(
                        frame,
                        measurement,
                        (20, 25 + i * 25),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.52,
                        (0, 255, 0),
                        2
                    )

                # =================================
                # TERMINAL OUTPUT
                # =================================

                frame_count += 1

                if frame_count % 15 == 0:

                    print(
                        f"Posture: {movement} | "
                        f"Walking: {is_walking} | "
                        f"Direction: {walking_direction} | "
                        f"Score: {walking_results['movement_score']} | "
                        f"Left Leg: {walking_results['left_leg_movement']} | "
                        f"Right Leg: {walking_results['right_leg_movement']} | "
                        f"Steps: {walking_results['alternating_steps']}"
                    )

            # =================================
            # DISPLAY WEBCAM
            # =================================

            cv2.imshow(
                "SafeStep AI - Complete 3D Movement",
                frame
            )

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break


finally:

    camera.release()
    detector.close()
    cv2.destroyAllWindows()
