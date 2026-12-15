
import math
import time
from collections import deque


class MovementAnalyzer:

    def __init__(self):

        # =====================================
        # POSTURE HISTORY
        # =====================================

        self.angle_history = deque(maxlen=7)

        self.current_movement = "Other"

        self.candidate_state = None
        self.candidate_since = None

        # =====================================
        # WALKING HISTORY
        # =====================================

        self.previous_left_ankle = None
        self.previous_right_ankle = None

        self.walking_history = deque(maxlen=45)

        self.previous_body_center = None

    # =====================================
    # 1. 3D ANGLE CALCULATION
    # =====================================

    def calculate_angle_3d(self, point_a, point_b, point_c):

        vector_1 = [
            point_a.x - point_b.x,
            point_a.y - point_b.y,
            point_a.z - point_b.z
        ]

        vector_2 = [
            point_c.x - point_b.x,
            point_c.y - point_b.y,
            point_c.z - point_b.z
        ]

        dot_product = sum(
            a * b for a, b in zip(vector_1, vector_2)
        )

        magnitude_1 = math.sqrt(
            sum(a * a for a in vector_1)
        )

        magnitude_2 = math.sqrt(
            sum(a * a for a in vector_2)
        )

        denominator = magnitude_1 * magnitude_2

        if denominator == 0:
            return 0.0

        cosine = dot_product / denominator
        cosine = max(-1.0, min(1.0, cosine))

        return math.degrees(math.acos(cosine))

    # =====================================
    # 2. 3D HIP ANALYSIS
    # =====================================

    def analyze_hip_3d(self, landmarks):

        left_shoulder = landmarks[11]
        left_hip = landmarks[23]
        left_knee = landmarks[25]

        right_shoulder = landmarks[12]
        right_hip = landmarks[24]
        right_knee = landmarks[26]

        left_angle = self.calculate_angle_3d(
            left_shoulder,
            left_hip,
            left_knee
        )

        right_angle = self.calculate_angle_3d(
            right_shoulder,
            right_hip,
            right_knee
        )

        return {
            "left_hip_angle_3d": round(left_angle, 2),
            "right_hip_angle_3d": round(right_angle, 2)
        }

    # =====================================
    # 3. TRUNK INCLINATION
    # =====================================

    def analyze_trunk_inclination(self, landmarks):

        left_shoulder = landmarks[11]
        right_shoulder = landmarks[12]

        left_hip = landmarks[23]
        right_hip = landmarks[24]

        shoulder_x = (
            left_shoulder.x + right_shoulder.x
        ) / 2

        shoulder_y = (
            left_shoulder.y + right_shoulder.y
        ) / 2

        shoulder_z = (
            left_shoulder.z + right_shoulder.z
        ) / 2

        hip_x = (
            left_hip.x + right_hip.x
        ) / 2

        hip_y = (
            left_hip.y + right_hip.y
        ) / 2

        hip_z = (
            left_hip.z + right_hip.z
        ) / 2

        dx = shoulder_x - hip_x
        dy = shoulder_y - hip_y
        dz = shoulder_z - hip_z

        vertical_angle = math.degrees(
            math.atan2(
                math.sqrt(dx * dx + dz * dz),
                abs(dy)
            )
        )

        return {
            "trunk_inclination_3d": round(
                vertical_angle, 2
            )
        }

    # =====================================
    # 4. TRUNK DIRECTION
    # =====================================

    def analyze_trunk_direction(self, landmarks):

        left_shoulder = landmarks[11]
        right_shoulder = landmarks[12]

        left_hip = landmarks[23]
        right_hip = landmarks[24]

        shoulder_x = (
            left_shoulder.x + right_shoulder.x
        ) / 2

        shoulder_y = (
            left_shoulder.y + right_shoulder.y
        ) / 2

        shoulder_z = (
            left_shoulder.z + right_shoulder.z
        ) / 2

        hip_x = (
            left_hip.x + right_hip.x
        ) / 2

        hip_y = (
            left_hip.y + right_hip.y
        ) / 2

        hip_z = (
            left_hip.z + right_hip.z
        ) / 2

        dx = shoulder_x - hip_x
        dy = shoulder_y - hip_y
        dz = shoulder_z - hip_z

        forward_backward = math.degrees(
            math.atan2(dz, abs(dy))
        )

        left_right = math.degrees(
            math.atan2(dx, abs(dy))
        )

        return {
            "forward_backward_angle": round(
                forward_backward, 2
            ),
            "left_right_angle": round(
                left_right, 2
            )
        }

    # =====================================
    # 5. BODY ROTATION
    # =====================================

    def analyze_body_rotation(self, landmarks):

        left_shoulder = landmarks[11]
        right_shoulder = landmarks[12]

        left_hip = landmarks[23]
        right_hip = landmarks[24]

        shoulder_dx = (
            right_shoulder.x - left_shoulder.x
        )

        shoulder_dz = (
            right_shoulder.z - left_shoulder.z
        )

        shoulder_rotation = math.degrees(
            math.atan2(shoulder_dz, shoulder_dx)
        )

        hip_dx = right_hip.x - left_hip.x
        hip_dz = right_hip.z - left_hip.z

        hip_rotation = math.degrees(
            math.atan2(hip_dz, hip_dx)
        )

        rotation_difference = (
            shoulder_rotation - hip_rotation
        )

        rotation_difference = (
            rotation_difference + 180
        ) % 360 - 180

        return {
            "shoulder_rotation": round(
                shoulder_rotation, 2
            ),
            "hip_rotation": round(
                hip_rotation, 2
            ),
            "rotation_difference": round(
                rotation_difference, 2
            )
        }

    # =====================================
    # 6. ORIGINAL 2D HIP ANALYSIS
    # =====================================

    def analyze_hip(self, landmarks):

        left_shoulder = landmarks[11]
        left_hip = landmarks[23]
        left_knee = landmarks[25]

        right_shoulder = landmarks[12]
        right_hip = landmarks[24]
        right_knee = landmarks[26]

        left_angle = self.calculate_angle(
            left_shoulder,
            left_hip,
            left_knee
        )

        right_angle = self.calculate_angle(
            right_shoulder,
            right_hip,
            right_knee
        )

        return {
            "left_hip_angle": round(left_angle, 2),
            "right_hip_angle": round(right_angle, 2)
        }

    # =====================================
    # 7. ORIGINAL 2D ANGLE CALCULATION
    # =====================================

    def calculate_angle(self, point_a, point_b, point_c):

        angle = math.degrees(
            math.atan2(
                point_c.y - point_b.y,
                point_c.x - point_b.x
            ) -
            math.atan2(
                point_a.y - point_b.y,
                point_a.x - point_b.x
            )
        )

        angle = abs(angle)

        if angle > 180:
            angle = 360 - angle

        return angle

    # =====================================
    # 8. ORIGINAL 2D KNEE ANALYSIS
    # =====================================

    def analyze_knee(self, landmarks):

        left_hip = landmarks[23]
        left_knee = landmarks[25]
        left_ankle = landmarks[27]

        right_hip = landmarks[24]
        right_knee = landmarks[26]
        right_ankle = landmarks[28]

        left_angle = self.calculate_angle(
            left_hip,
            left_knee,
            left_ankle
        )

        right_angle = self.calculate_angle(
            right_hip,
            right_knee,
            right_ankle
        )

        return {
            "left_knee_angle": round(left_angle, 2),
            "right_knee_angle": round(right_angle, 2)
        }

    # =====================================
    # 9. 3D KNEE ANALYSIS
    # =====================================

    def analyze_knee_3d(self, landmarks):

        left_hip = landmarks[23]
        left_knee = landmarks[25]
        left_ankle = landmarks[27]

        right_hip = landmarks[24]
        right_knee = landmarks[26]
        right_ankle = landmarks[28]

        left_angle = self.calculate_angle_3d(
            left_hip,
            left_knee,
            left_ankle
        )

        right_angle = self.calculate_angle_3d(
            right_hip,
            right_knee,
            right_ankle
        )

        return {
            "left_knee_angle_3d": round(left_angle, 2),
            "right_knee_angle_3d": round(right_angle, 2)
        }

    # =====================================
    # 10. STANDING DETECTION
    # =====================================

    def detect_standing(self, landmarks):

        hip_data = self.analyze_hip_3d(landmarks)
        knee_data = self.analyze_knee_3d(landmarks)
        trunk_data = self.analyze_trunk_inclination(landmarks)

        angles = [
            hip_data["left_hip_angle_3d"],
            hip_data["right_hip_angle_3d"],
            knee_data["left_knee_angle_3d"],
            knee_data["right_knee_angle_3d"],
            trunk_data["trunk_inclination_3d"]
        ]

        self.angle_history.append(angles)

        averaged = [
            sum(frame[i] for frame in self.angle_history)
            / len(self.angle_history)
            for i in range(5)
        ]

        left_hip, right_hip, left_knee, right_knee, trunk = averaged

        if self.current_movement == "Standing":

            standing = (
                left_hip >= 140 and
                right_hip >= 140 and
                left_knee >= 135 and
                right_knee >= 135 and
                trunk <= 35
            )

        else:

            standing = (
                left_hip >= 150 and
                right_hip >= 150 and
                left_knee >= 145 and
                right_knee >= 145 and
                trunk <= 25
            )

        sitting = (
            55 <= left_hip <= 120 and
            55 <= right_hip <= 120 and
            55 <= left_knee <= 130 and
            55 <= right_knee <= 130 and
            trunk <= 50
        )

        if standing:
            detected_movement = "Standing"

        elif sitting:
            detected_movement = "Sitting"

        else:
            detected_movement = "Other"

        if detected_movement == self.current_movement:

            self.candidate_state = None
            self.candidate_since = None

        else:

            if self.candidate_state != detected_movement:

                self.candidate_state = detected_movement
                self.candidate_since = time.monotonic()

            elif time.monotonic() - self.candidate_since >= 0.7:

                self.current_movement = detected_movement

                self.candidate_state = None
                self.candidate_since = None

        return {
            "movement": self.current_movement,
            "is_standing": self.current_movement == "Standing",
            "is_sitting": self.current_movement == "Sitting",
            "averaged_angles": {
                "left_hip": round(left_hip, 2),
                "right_hip": round(right_hip, 2),
                "left_knee": round(left_knee, 2),
                "right_knee": round(right_knee, 2),
                "trunk": round(trunk, 2)
            }
        }

    # =====================================
    # 11. WALKING RESULT HELPER
    # =====================================

    def empty_walking_result(self, direction="Unknown"):

        return {
            "is_walking": False,
            "walking_direction": direction,
            "movement_score": 0.0,
            "alternating_steps": 0,
            "left_leg_movement": 0.0,
            "right_leg_movement": 0.0,
            "left_knee_change": 0.0,
            "right_knee_change": 0.0,
            "horizontal_change": 0.0,
            "body_scale_change": 0.0
        }

    # =====================================
    # 12. WALKING MOVEMENT RANGE
    # =====================================

    @staticmethod
    def coordinate_range(points, axis):

        values = [
            point[axis]
            for point in points
            if point is not None
        ]

        if len(values) < 3:
            return 0.0

        return max(values) - min(values)

    # =====================================
    # 13. MOVEMENT REVERSAL COUNT
    # =====================================

    @staticmethod
    def count_reversals(values, threshold=0.015):

        if len(values) < 5:
            return 0

        directions = []

        for i in range(1, len(values)):

            difference = values[i] - values[i - 1]

            if difference >= threshold:
                directions.append(1)

            elif difference <= -threshold:
                directions.append(-1)

        reversals = 0

        for i in range(1, len(directions)):

            if directions[i] != directions[i - 1]:
                reversals += 1

        return reversals

    # =====================================
    # 14. FOUR-DIRECTION WALKING DETECTION
    # =====================================

    def analyze_walking(self, landmarks):
        """
        Experimental webcam walking detection.

        Supports:
            - Stationary standing
            - Forward walking
            - Backward walking
            - Left walking
            - Right walking
            - Walking in place

        Supports front-facing and side-facing views.

        Uses:
            - Relative ankle movement
            - Knee-angle variation
            - Alternating leg movement
            - Body-center displacement
            - Body-scale changes

        MediaPipe Z is estimated depth,
        not physical distance.
        """

        # =====================================
        # 1. VALIDATE LANDMARKS
        # =====================================

        if landmarks is None or len(landmarks) < 33:

            self.walking_history.clear()

            return self.empty_walking_result()

        # Shoulders and hips must be visible.
        required_points = [11, 12, 23, 24]

        for index in required_points:

            visibility = getattr(
                landmarks[index],
                "visibility",
                1.0
            )

            if visibility is None or visibility < 0.5:

                self.walking_history.clear()

                return self.empty_walking_result()

        # =====================================
        # 2. CHECK LEG VISIBILITY
        # =====================================

        left_visibility = getattr(
            landmarks[27],
            "visibility",
            1.0
        )

        right_visibility = getattr(
            landmarks[28],
            "visibility",
            1.0
        )

        left_visible = (
            left_visibility is not None
            and left_visibility >= 0.3
        )

        right_visible = (
            right_visibility is not None
            and right_visibility >= 0.3
        )

        if not left_visible and not right_visible:

            self.walking_history.clear()

            return self.empty_walking_result()

        # =====================================
        # 3. HIP CENTER
        # =====================================

        hip_x = (
            landmarks[23].x + landmarks[24].x
        ) / 2

        hip_y = (
            landmarks[23].y + landmarks[24].y
        ) / 2

        hip_z = (
            landmarks[23].z + landmarks[24].z
        ) / 2

        # =====================================
        # 4. BODY SCALE
        # =====================================

        body_height = (
            max(
                landmarks[i].y
                for i in [11, 12, 23, 24, 25, 26]
            )
            -
            min(
                landmarks[i].y
                for i in [11, 12, 23, 24, 25, 26]
            )
        )

        # =====================================
        # 5. RELATIVE ANKLE POSITIONS
        # =====================================

        left_ankle = None
        right_ankle = None

        if left_visible:

            left_ankle = (
                landmarks[27].x - hip_x,
                landmarks[27].y - hip_y,
                landmarks[27].z - hip_z
            )

        if right_visible:

            right_ankle = (
                landmarks[28].x - hip_x,
                landmarks[28].y - hip_y,
                landmarks[28].z - hip_z
            )

        # =====================================
        # 6. KNEE ANGLES
        # =====================================

        left_knee = None
        right_knee = None

        if left_visible:

            left_knee_visibility = getattr(
                landmarks[25],
                "visibility",
                1.0
            )

            if (
                left_knee_visibility is not None
                and left_knee_visibility >= 0.3
            ):

                left_knee = self.calculate_angle_3d(
                    landmarks[23],
                    landmarks[25],
                    landmarks[27]
                )

        if right_visible:

            right_knee_visibility = getattr(
                landmarks[26],
                "visibility",
                1.0
            )

            if (
                right_knee_visibility is not None
                and right_knee_visibility >= 0.3
            ):

                right_knee = self.calculate_angle_3d(
                    landmarks[24],
                    landmarks[26],
                    landmarks[28]
                )

        # =====================================
        # 7. SAVE FRAME HISTORY
        # =====================================

        self.walking_history.append({

            "center_x": hip_x,
            "center_y": hip_y,
            "center_z": hip_z,

            "body_height": body_height,

            "left": left_ankle,
            "right": right_ankle,

            "left_knee": left_knee,
            "right_knee": right_knee,

            "left_visible": left_visible,
            "right_visible": right_visible

        })

        history = list(self.walking_history)[-30:]

        # Allow history to build before deciding.

        if len(history) < 15:

            return self.empty_walking_result("Detecting")

        # =====================================
        # 8. GET RELIABLE LEG HISTORY
        # =====================================

        left_points = [
            item["left"]
            for item in history
            if item["left"] is not None
        ]

        right_points = [
            item["right"]
            for item in history
            if item["right"] is not None
        ]

        left_reliable = len(left_points) >= 8
        right_reliable = len(right_points) >= 8

        if not left_reliable and not right_reliable:

            return self.empty_walking_result("Unknown")

        # =====================================
        # 9. CALCULATE 3D LEG MOVEMENT
        # =====================================

        left_ranges = [
            self.coordinate_range(left_points, axis)
            for axis in range(3)
        ]

        right_ranges = [
            self.coordinate_range(right_points, axis)
            for axis in range(3)
        ]

        left_movement = math.sqrt(
            sum(value ** 2 for value in left_ranges)
        )

        right_movement = math.sqrt(
            sum(value ** 2 for value in right_ranges)
        )

        reliable_movements = []

        if left_reliable:
            reliable_movements.append(left_movement)

        if right_reliable:
            reliable_movements.append(right_movement)

        average_leg_movement = (
            sum(reliable_movements) / len(reliable_movements)
        )

        maximum_leg_movement = max(reliable_movements)

        # =====================================
        # 10. KNEE FLEXION VARIATION
        # =====================================

        left_knee_values = [
            item["left_knee"]
            for item in history
            if item["left_knee"] is not None
        ]

        right_knee_values = [
            item["right_knee"]
            for item in history
            if item["right_knee"] is not None
        ]

        left_knee_range = (
            max(left_knee_values) - min(left_knee_values)
            if len(left_knee_values) >= 5
            else 0.0
        )

        right_knee_range = (
            max(right_knee_values) - min(right_knee_values)
            if len(right_knee_values) >= 5
            else 0.0
        )

        reliable_knee_changes = []

        if left_reliable and len(left_knee_values) >= 5:
            reliable_knee_changes.append(left_knee_range)

        if right_reliable and len(right_knee_values) >= 5:
            reliable_knee_changes.append(right_knee_range)

        maximum_knee_change = (
            max(reliable_knee_changes)
            if reliable_knee_changes
            else 0.0
        )

        # =====================================
        # 11. ALTERNATING LEG MOVEMENT
        # =====================================

        transitions = 0

        paired_frames = [
            item
            for item in history
            if (
                item["left"] is not None
                and item["right"] is not None
            )
        ]

        if len(paired_frames) >= 8:

            separation_axes = []

            for axis in range(3):

                separation = [
                    item["left"][axis] - item["right"][axis]
                    for item in paired_frames
                ]

                separation_axes.append(separation)

            best_separation = max(
                separation_axes,
                key=lambda values: max(values) - min(values)
            )

            transitions = self.count_reversals(
                best_separation,
                threshold=0.015
            )

        alternating = transitions >= 3

        # =====================================
        # 12. FRONT-FACING WALKING
        # =====================================

        front_walking = (

            average_leg_movement >= 0.035

            and maximum_leg_movement >= 0.055

            and (
                transitions >= 3
                or maximum_knee_change >= 12.0
            )

        )

        # =====================================
        # 13. SIDE-FACING WALKING
        # =====================================

        side_walking = (

            maximum_leg_movement >= 0.060

            and maximum_knee_change >= 12.0

        ) or (

            maximum_leg_movement >= 0.070

            and transitions >= 3

        )

        # =====================================
        # 14. FINAL WALKING DECISION
        # =====================================

        is_walking = (
            front_walking or side_walking
        )

        # =====================================
        # 15. GLOBAL BODY MOVEMENT
        # =====================================

        first = history[0]
        last = history[-1]

        horizontal_change = (
            last["center_x"] - first["center_x"]
        )

        vertical_change = (
            last["center_y"] - first["center_y"]
        )

        depth_change = (
            last["center_z"] - first["center_z"]
        )

        first_height = first["body_height"]
        last_height = last["body_height"]

        scale_change = (

            (last_height - first_height) / first_height

            if first_height > 0.001

            else 0.0

        )

        # =====================================
        # 16. FOUR-DIRECTION CLASSIFICATION
        # =====================================

        walking_direction = "Stationary"

        if is_walking:

            # Walking toward webcam.

            if scale_change >= 0.10:

                walking_direction = "Forward"

            # Walking away from webcam.

            elif scale_change <= -0.10:

                walking_direction = "Backward"

            # Walking toward right side of image.

            elif horizontal_change >= 0.04:

                walking_direction = "Right"

            # Walking toward left side of image.

            elif horizontal_change <= -0.04:

                walking_direction = "Left"

            # Walking without significant global movement.

            else:

                walking_direction = "In Place"

        # =====================================
        # 17. MOVEMENT SCORE
        # =====================================

        movement_score = average_leg_movement

        # =====================================
        # 18. RETURN RESULTS
        # =====================================

        return {

            "is_walking": is_walking,

            "walking_direction": walking_direction,

            "movement_score": round(
                movement_score, 4
            ),

            "alternating_steps": transitions,

            "left_leg_movement": round(
                left_movement, 4
            ),

            "right_leg_movement": round(
                right_movement, 4
            ),

            "left_knee_change": round(
                left_knee_range, 2
            ),

            "right_knee_change": round(
                right_knee_range, 2
            ),

            "horizontal_change": round(
                horizontal_change, 4
            ),

            "body_scale_change": round(
                scale_change, 4
            )

        }
