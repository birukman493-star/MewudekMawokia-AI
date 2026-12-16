
import math
import time
from collections import deque


class MovementAnalyzer:

    def __init__(self):

        # =====================================
        # 1. POSTURE HISTORY
        # =====================================

        self.angle_history = deque(maxlen=5)

        self.current_movement = "Other"

        self.candidate_state = None
        self.candidate_since = None

        self.posture_debounce = 0.45

        # =====================================
        # 2. WALKING HISTORY
        # =====================================

        self.walking_history = deque(maxlen=45)

        self.current_walking_direction = "Stationary"

        self.walking_warmup = 12
        self.walking_window = 30

        # =====================================
        # 3. WALKING THRESHOLDS
        # =====================================

        self.minimum_leg_movement = 0.10
        self.minimum_knee_change = 7.0
        self.minimum_alternations = 2

        self.direction_threshold = 0.08
        self.minimum_leg_separation = 0.08

        self.minimum_walking_knee_change = 7.0

        self.minimum_in_place_movement = 0.10
        self.minimum_side_movement = 0.09

        self.minimum_vertical_alternation = 0.025
        self.minimum_individual_leg_movement = 0.035

        # Forward/backward scale thresholds.
        self.forward_scale_threshold = 0.045
        self.backward_scale_threshold = -0.045

        self.forward_depth_threshold = -0.055
        self.backward_depth_threshold = 0.055

        self.horizontal_direction_threshold = 0.055

        # =====================================
        # 4. LANDMARK SETTINGS
        # =====================================

        self.visibility_threshold = 0.25

        # =====================================
        # 5. MOVEMENT FILTER SETTINGS
        # =====================================

        self.reversal_threshold = 0.012

        self.minimum_body_height = 0.03

        self.direction_confidence_margin = 1.15

        self.location_change_threshold = 0.12

        self.in_place_knee_threshold = 9.0

        # In-place walking thresholds.
        self.minimum_foot_lift = 0.025
        self.minimum_foot_alternation = 2
        self.minimum_in_place_knee_change = 6.0

        # Camera-distance movement thresholds.
        self.minimum_apparent_height_change = 0.045
        self.minimum_shoulder_width_change = 0.025

        # Activity state.
        self.current_activity = "Stationary"

        # =====================================
        # 6. FALL DETECTION SETTINGS
        # =====================================

        self.fall_history = deque(maxlen=60)

        self.fall_state = "Normal"
        self.fall_alert = False

        self.fall_drop_threshold = 0.12
        self.fall_angle_threshold = 55.0

        self.fall_confirmation_time = 1.2
        self.fall_detection_window = 0.8

        self.fall_candidate_since = None
        self.fall_detected_since = None

        self.previous_fall_state = "Normal"

        # Additional fall-detection settings.
        self.fall_recent_drop_time = None

        self.fall_candidate_timeout = 2.5

        self.fall_reset_angle = 35.0

    # =====================================
    # 7. LANDMARK VALIDATION
    # =====================================

    def is_visible(self, landmark, threshold=None):

        if threshold is None:
            threshold = self.visibility_threshold

        visibility = getattr(landmark, "visibility", 1.0)

        if visibility is None:
            return False

        return visibility >= threshold

    def valid_landmarks(self, landmarks, required=None):

        if landmarks is None or len(landmarks) < 29:
            return False

        if required is not None:

            return all(
                self.is_visible(landmarks[index])
                for index in required
            )

        groups = [
            [11, 12],
            [23, 24],
            [25, 26],
            [27, 28]
        ]

        for group in groups:

            if not any(
                self.is_visible(landmarks[index])
                for index in group
            ):
                return False

        return True

    # =====================================
    # 8. 2D ANGLE CALCULATION
    # =====================================

    def calculate_angle(self, point_a, point_b, point_c):

        try:

            vector_1 = (
                point_a.x - point_b.x,
                point_a.y - point_b.y
            )

            vector_2 = (
                point_c.x - point_b.x,
                point_c.y - point_b.y
            )

            dot_product = (
                vector_1[0] * vector_2[0]
                + vector_1[1] * vector_2[1]
            )

            magnitude_1 = math.hypot(*vector_1)
            magnitude_2 = math.hypot(*vector_2)

            denominator = magnitude_1 * magnitude_2

            if denominator < 1e-8:
                return 0.0

            cosine = dot_product / denominator
            cosine = max(-1.0, min(1.0, cosine))

            return round(
                math.degrees(math.acos(cosine)), 2
            )

        except (AttributeError, TypeError, ValueError):

            return 0.0

    # =====================================
    # 9. 3D ANGLE CALCULATION
    # =====================================

    def calculate_angle_3d(self, point_a, point_b, point_c):

        try:

            vector_1 = (
                point_a.x - point_b.x,
                point_a.y - point_b.y,
                point_a.z - point_b.z
            )

            vector_2 = (
                point_c.x - point_b.x,
                point_c.y - point_b.y,
                point_c.z - point_b.z
            )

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

            if denominator < 1e-8:
                return 0.0

            cosine = dot_product / denominator
            cosine = max(-1.0, min(1.0, cosine))

            return round(
                math.degrees(math.acos(cosine)), 2
            )

        except (AttributeError, TypeError, ValueError):

            return 0.0

    # =====================================
    # 10. 2D KNEE ANALYSIS
    # =====================================

    def analyze_knee(self, landmarks):

        return {
            "left_knee_angle": self.calculate_angle(
                landmarks[23], landmarks[25], landmarks[27]
            ),

            "right_knee_angle": self.calculate_angle(
                landmarks[24], landmarks[26], landmarks[28]
            )
        }

    # =====================================
    # 11. 3D KNEE ANALYSIS
    # =====================================

    def analyze_knee_3d(self, landmarks):

        return {
            "left_knee_angle_3d": self.calculate_angle_3d(
                landmarks[23], landmarks[25], landmarks[27]
            ),

            "right_knee_angle_3d": self.calculate_angle_3d(
                landmarks[24], landmarks[26], landmarks[28]
            )
        }

    # =====================================
    # 12. 2D HIP ANALYSIS
    # =====================================

    def analyze_hip(self, landmarks):

        return {
            "left_hip_angle": self.calculate_angle(
                landmarks[11], landmarks[23], landmarks[25]
            ),

            "right_hip_angle": self.calculate_angle(
                landmarks[12], landmarks[24], landmarks[26]
            )
        }

    # =====================================
    # 13. 3D HIP ANALYSIS
    # =====================================

    def analyze_hip_3d(self, landmarks):

        return {
            "left_hip_angle_3d": self.calculate_angle_3d(
                landmarks[11], landmarks[23], landmarks[25]
            ),

            "right_hip_angle_3d": self.calculate_angle_3d(
                landmarks[12], landmarks[24], landmarks[26]
            )
        }

    # =====================================
    # 14. TRUNK INCLINATION
    # =====================================

    def analyze_trunk_inclination(self, landmarks):

        try:

            shoulder_x = (
                landmarks[11].x + landmarks[12].x
            ) / 2

            shoulder_y = (
                landmarks[11].y + landmarks[12].y
            ) / 2

            shoulder_z = (
                landmarks[11].z + landmarks[12].z
            ) / 2

            hip_x = (
                landmarks[23].x + landmarks[24].x
            ) / 2

            hip_y = (
                landmarks[23].y + landmarks[24].y
            ) / 2

            hip_z = (
                landmarks[23].z + landmarks[24].z
            ) / 2

            dx = shoulder_x - hip_x
            dy = hip_y - shoulder_y
            dz = shoulder_z - hip_z

            forward_backward = math.degrees(
                math.atan2(dz, abs(dy) + 1e-8)
            )

            left_right = math.degrees(
                math.atan2(dx, abs(dy) + 1e-8)
            )

            total = math.degrees(
                math.atan2(
                    math.sqrt(dx ** 2 + dz ** 2),
                    abs(dy) + 1e-8
                )
            )

            return {
                "trunk_inclination_3d": round(total, 2),
                "forward_backward_angle": round(
                    forward_backward, 2
                ),
                "left_right_angle": round(left_right, 2)
            }

        except (AttributeError, TypeError, ValueError):

            return {
                "trunk_inclination_3d": 0.0,
                "forward_backward_angle": 0.0,
                "left_right_angle": 0.0
            }

    # =====================================
    # 15. TRUNK DIRECTION
    # =====================================

    def analyze_trunk_direction(self, landmarks):

        data = self.analyze_trunk_inclination(landmarks)

        forward_angle = data["forward_backward_angle"]
        side_angle = data["left_right_angle"]

        threshold = 8.0

        if forward_angle > threshold:
            forward_direction = "Forward"

        elif forward_angle < -threshold:
            forward_direction = "Backward"

        else:
            forward_direction = "Neutral"

        if side_angle > threshold:
            side_direction = "Right"

        elif side_angle < -threshold:
            side_direction = "Left"

        else:
            side_direction = "Neutral"

        return {
            "forward_backward_angle": forward_angle,
            "left_right_angle": side_angle,
            "forward_direction": forward_direction,
            "side_direction": side_direction
        }

    # =====================================
    # 16. BODY ROTATION
    # =====================================

    def analyze_body_rotation(self, landmarks):

        try:

            shoulder_dx = (
                landmarks[12].x - landmarks[11].x
            )

            shoulder_dz = (
                landmarks[12].z - landmarks[11].z
            )

            hip_dx = (
                landmarks[24].x - landmarks[23].x
            )

            hip_dz = (
                landmarks[24].z - landmarks[23].z
            )

            shoulder_rotation = math.degrees(
                math.atan2(shoulder_dz, shoulder_dx)
            )

            hip_rotation = math.degrees(
                math.atan2(hip_dz, hip_dx)
            )

            difference = (
                shoulder_rotation - hip_rotation + 180
            ) % 360 - 180

            return {
                "shoulder_rotation": round(
                    shoulder_rotation, 2
                ),
                "hip_rotation": round(hip_rotation, 2),
                "rotation_difference": round(difference, 2)
            }

        except (AttributeError, TypeError, ValueError):

            return {
                "shoulder_rotation": 0.0,
                "hip_rotation": 0.0,
                "rotation_difference": 0.0
            }

    # =====================================
    # 17. STANDING AND SITTING DETECTION
    # =====================================

    def detect_standing(self, landmarks):

        if not self.valid_landmarks(
            landmarks,
            required=[11, 12, 23, 24, 25, 26, 27, 28]
        ):

            return {
                "movement": self.current_movement,
                "is_standing": self.current_movement == "Standing",
                "is_sitting": self.current_movement == "Sitting",
                "averaged_angles": {}
            }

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

        average_hip = (left_hip + right_hip) / 2
        average_knee = (left_knee + right_knee) / 2

        if self.current_movement == "Standing":

            standing = (
                average_hip >= 130
                and average_knee >= 125
                and trunk <= 45
            )

        else:

            standing = (
                average_hip >= 140
                and average_knee >= 135
                and trunk <= 40
            )

        sitting = (
            55 <= average_hip <= 125
            and 55 <= average_knee <= 140
            and trunk <= 55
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

            elif (
                self.candidate_since is not None
                and time.monotonic() - self.candidate_since
                >= self.posture_debounce
            ):

                self.current_movement = detected_movement

                self.candidate_state = None
                self.candidate_since = None

                if self.current_movement == "Sitting":
                    self.reset_walking_history()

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
    # 18. EMPTY WALKING RESULT
    # =====================================

    def empty_walking_result(self, direction="Stationary"):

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
            "body_scale_change": 0.0,
            "shoulder_width_change": 0.0,
            "depth_change": 0.0,
            "separation_change": 0.0,
            "vertical_alternations": 0,
            "left_vertical_reversals": 0,
            "right_vertical_reversals": 0,
            "left_foot_lift": 0.0,
            "right_foot_lift": 0.0,
            "individual_alternation": False,
            "activity": "Stationary"
        }

    # =====================================
    # 19. RESET WALKING HISTORY
    # =====================================

    def reset_walking_history(self):

        self.walking_history.clear()

        self.current_walking_direction = "Stationary"

        self.current_activity = "Stationary"

    # =====================================
    # 20. MOVEMENT RANGE
    # =====================================

    @staticmethod
    def coordinate_range(values):

        if len(values) < 3:
            return 0.0

        return max(values) - min(values)

    # =====================================
    # 21. COUNT MOVEMENT REVERSALS
    # =====================================

    @staticmethod
    def count_reversals(values, threshold=0.012):

        if len(values) < 5:
            return 0

        directions = []

        for i in range(1, len(values)):

            difference = values[i] - values[i - 1]

            if difference >= threshold:
                directions.append(1)

            elif difference <= -threshold:
                directions.append(-1)

            else:
                directions.append(0)

        reversals = 0
        previous_direction = 0

        for direction in directions:

            if direction == 0:
                continue

            if (
                previous_direction != 0
                and direction != previous_direction
            ):
                reversals += 1

            previous_direction = direction

        return reversals

    # =====================================
    # 22. WALKING DETECTION
    # =====================================

    def analyze_walking(self, landmarks):

        if self.current_movement == "Sitting":

            self.reset_walking_history()

            return self.empty_walking_result()

        required = [11, 12, 23, 24, 25, 26, 27, 28]

        if not self.valid_landmarks(
            landmarks,
            required=required
        ):

            result = self.empty_walking_result("Detecting")
            result["activity"] = "Detecting"

            return result

        # =====================================
        # 22.1 BODY CENTER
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
        # 22.2 APPARENT BODY SIZE
        # =====================================

        body_indices = [
            11, 12, 23, 24, 25, 26, 27, 28
        ]

        body_y_values = [
            landmarks[i].y for i in body_indices
        ]

        body_x_values = [
            landmarks[i].x for i in body_indices
        ]

        apparent_height = (
            max(body_y_values) - min(body_y_values)
        )

        apparent_width = (
            max(body_x_values) - min(body_x_values)
        )

        shoulder_width = abs(
            landmarks[12].x - landmarks[11].x
        )

        shoulder_y = (
            landmarks[11].y + landmarks[12].y
        ) / 2

        torso_height = abs(shoulder_y - hip_y)

        if (
            torso_height < self.minimum_body_height
            or apparent_height < 0.08
        ):

            result = self.empty_walking_result("Detecting")
            result["activity"] = "Detecting"

            return result

        # =====================================
        # 22.3 NORMALIZED ANKLE POSITIONS
        # =====================================

        left_ankle = (
            (landmarks[27].x - hip_x) / apparent_height,
            (landmarks[27].y - hip_y) / apparent_height,
            (landmarks[27].z - hip_z) / apparent_height
        )

        right_ankle = (
            (landmarks[28].x - hip_x) / apparent_height,
            (landmarks[28].y - hip_y) / apparent_height,
            (landmarks[28].z - hip_z) / apparent_height
        )

        # =====================================
        # 22.4 KNEE ANGLES
        # =====================================

        left_knee = self.calculate_angle(
            landmarks[23], landmarks[25], landmarks[27]
        )

        right_knee = self.calculate_angle(
            landmarks[24], landmarks[26], landmarks[28]
        )

        # =====================================
        # 22.5 STORE FRAME HISTORY
        # =====================================

        self.walking_history.append({

            "center_x": hip_x,
            "center_y": hip_y,
            "center_z": hip_z,

            "body_height": torso_height,
            "apparent_height": apparent_height,
            "apparent_width": apparent_width,
            "shoulder_width": shoulder_width,

            "left": left_ankle,
            "right": right_ankle,

            "left_knee": left_knee,
            "right_knee": right_knee

        })

        history = list(self.walking_history)

        if len(history) < self.walking_warmup:

            result = self.empty_walking_result("Detecting")
            result["activity"] = "Detecting"

            return result

        history = history[-self.walking_window:]

        # =====================================
        # 22.6 INDIVIDUAL LEG MOVEMENT
        # =====================================

        left_points = [item["left"] for item in history]
        right_points = [item["right"] for item in history]

        left_ranges = [
            self.coordinate_range([
                point[axis] for point in left_points
            ])
            for axis in range(3)
        ]

        right_ranges = [
            self.coordinate_range([
                point[axis] for point in right_points
            ])
            for axis in range(3)
        ]

        left_movement = math.sqrt(
            sum(value ** 2 for value in left_ranges)
        )

        right_movement = math.sqrt(
            sum(value ** 2 for value in right_ranges)
        )

        average_leg_movement = (
            left_movement + right_movement
        ) / 2

        maximum_leg_movement = max(
            left_movement, right_movement
        )

        minimum_leg_movement = min(
            left_movement, right_movement
        )

        # =====================================
        # 22.7 KNEE MOVEMENT
        # =====================================

        left_knee_change = self.coordinate_range([
            item["left_knee"] for item in history
        ])

        right_knee_change = self.coordinate_range([
            item["right_knee"] for item in history
        ])

        maximum_knee_change = max(
            left_knee_change, right_knee_change
        )

        # =====================================
        # 22.8 LEG ALTERNATION
        # =====================================

        alternating_steps = 0
        separation_change = 0.0

        for axis in (0, 1, 2):

            separation = [
                item["left"][axis] - item["right"][axis]
                for item in history
            ]

            current_range = self.coordinate_range(separation)

            current_reversals = self.count_reversals(
                separation,
                self.reversal_threshold
            )

            alternating_steps = max(
                alternating_steps, current_reversals
            )

            separation_change = max(
                separation_change, current_range
            )

        # =====================================
        # 22.9 VERTICAL FOOT MOVEMENT
        # =====================================

        left_foot_y = [
            item["left"][1] for item in history
        ]

        right_foot_y = [
            item["right"][1] for item in history
        ]

        vertical_separation = [
            left - right
            for left, right in zip(
                left_foot_y, right_foot_y
            )
        ]

        vertical_separation_change = self.coordinate_range(
            vertical_separation
        )

        vertical_alternations = self.count_reversals(
            vertical_separation,
            self.reversal_threshold
        )

        left_vertical_reversals = self.count_reversals(
            left_foot_y,
            self.reversal_threshold
        )

        right_vertical_reversals = self.count_reversals(
            right_foot_y,
            self.reversal_threshold
        )

        left_foot_lift = self.coordinate_range(left_foot_y)
        right_foot_lift = self.coordinate_range(right_foot_y)

        individual_alternation = (
            left_vertical_reversals >= 2
            and right_vertical_reversals >= 2
        )

        left_higher_count = sum(
            1 for left, right in zip(
                left_foot_y, right_foot_y
            )
            if left < right
        )

        right_higher_count = (
            len(vertical_separation) - left_higher_count
        )

        has_both_leg_phases = (
            left_higher_count >= 3
            and right_higher_count >= 3
        )

        # =====================================
        # 22.10 BODY DISPLACEMENT AND SCALE
        # =====================================

        endpoint_count = min(6, len(history))

        first_frames = history[:endpoint_count]
        last_frames = history[-endpoint_count:]

        def average_value(frames, key):

            return sum(
                item[key] for item in frames
            ) / len(frames)

        first_center_x = average_value(
            first_frames, "center_x"
        )

        last_center_x = average_value(
            last_frames, "center_x"
        )

        first_center_z = average_value(
            first_frames, "center_z"
        )

        last_center_z = average_value(
            last_frames, "center_z"
        )

        first_body_height = average_value(
            first_frames, "body_height"
        )

        last_body_height = average_value(
            last_frames, "body_height"
        )

        first_apparent_height = average_value(
            first_frames, "apparent_height"
        )

        last_apparent_height = average_value(
            last_frames, "apparent_height"
        )

        first_apparent_width = average_value(
            first_frames, "apparent_width"
        )

        last_apparent_width = average_value(
            last_frames, "apparent_width"
        )

        first_shoulder_width = average_value(
            first_frames, "shoulder_width"
        )

        last_shoulder_width = average_value(
            last_frames, "shoulder_width"
        )

        horizontal_change = (
            last_center_x - first_center_x
        ) / max(first_apparent_height, 0.001)

        depth_change = (
            last_center_z - first_center_z
        ) / max(first_body_height, 0.001)

        body_scale_change = (
            last_apparent_height - first_apparent_height
        ) / max(first_apparent_height, 0.001)

        shoulder_width_change = (
            last_shoulder_width - first_shoulder_width
        ) / max(first_shoulder_width, 0.001)

        apparent_width_change = (
            last_apparent_width - first_apparent_width
        ) / max(first_apparent_width, 0.001)

        # =====================================
        # 22.11 WALKING INDICATORS
        # =====================================

        enough_leg_movement = (
            maximum_leg_movement >= self.minimum_leg_movement
        )

        enough_knee_movement = (
            maximum_knee_change >= self.minimum_walking_knee_change
        )

        enough_individual_leg_movement = (
            minimum_leg_movement
            >= self.minimum_individual_leg_movement
        )

        enough_alternation = (
            alternating_steps >= self.minimum_alternations
            and separation_change >= self.minimum_leg_separation
        )

        enough_vertical_alternation = (
            vertical_alternations >= self.minimum_alternations
            and vertical_separation_change
            >= self.minimum_vertical_alternation
        )

        enough_foot_lifting = (
            left_foot_lift >= self.minimum_foot_lift
            and right_foot_lift >= self.minimum_foot_lift
        )

        enough_foot_reversals = (
            left_vertical_reversals >= self.minimum_foot_alternation
            and right_vertical_reversals >= self.minimum_foot_alternation
        )

        has_alternating_steps = (
            enough_alternation
            or enough_vertical_alternation
            or individual_alternation
            or (
                enough_foot_lifting
                and enough_foot_reversals
                and has_both_leg_phases
            )
        )

        # =====================================
        # 22.12 WALKING CLASSIFICATION
        # =====================================

        normal_walking = (
            enough_leg_movement
            and enough_knee_movement
            and has_alternating_steps
            and (
                enough_individual_leg_movement
                or maximum_leg_movement >= 0.16
            )
        )

        side_walking = (
            maximum_leg_movement >= self.minimum_side_movement
            and maximum_knee_change
            >= self.minimum_walking_knee_change
            and has_alternating_steps
        )

        in_place_walking = (
            enough_foot_lifting
            and has_both_leg_phases
            and (
                enough_foot_reversals
                or enough_vertical_alternation
                or individual_alternation
            )
            and maximum_knee_change
            >= self.minimum_in_place_knee_change
        )

        is_walking = (
            normal_walking
            or side_walking
            or in_place_walking
        )

        # =====================================
        # 22.13 MOVEMENT DIRECTION
        # =====================================

        direction = "Stationary"

        if is_walking:

            horizontal_strength = abs(horizontal_change)

            horizontal_movement = (
                horizontal_strength
                >= self.location_change_threshold
            )

            approaching = (
                body_scale_change
                >= self.minimum_apparent_height_change
                and (
                    shoulder_width_change
                    >= self.minimum_shoulder_width_change
                    or apparent_width_change
                    >= self.minimum_shoulder_width_change
                )
            )

            moving_away = (
                body_scale_change
                <= -self.minimum_apparent_height_change
                and (
                    shoulder_width_change
                    <= -self.minimum_shoulder_width_change
                    or apparent_width_change
                    <= -self.minimum_shoulder_width_change
                )
            )

            if horizontal_movement:

                direction = (
                    "Right"
                    if horizontal_change > 0
                    else "Left"
                )

            elif approaching:

                direction = "Forward"

            elif moving_away:

                direction = "Backward"

            elif in_place_walking:

                direction = "In Place"

            elif has_alternating_steps:

                direction = "In Place"

            else:

                direction = "Stationary"

        # =====================================
        # 22.14 INDEPENDENT ACTIVITY
        # =====================================

        if not is_walking:

            activity = "Stationary"

        elif direction == "In Place":

            activity = "Walking in Place"

        else:

            activity = "Walking"

        self.current_walking_direction = direction
        self.current_activity = activity

        # =====================================
        # 22.15 MOVEMENT SCORE
        # =====================================

        movement_score = (
            average_leg_movement * 250
            + maximum_knee_change * 0.8
            + alternating_steps * 4
        )

        movement_score = min(100.0, movement_score)

        if not is_walking:
            movement_score = 0.0

        # =====================================
        # 22.16 RETURN RESULTS
        # =====================================

        return {

            "is_walking": is_walking,

            "activity": activity,

            "walking_direction": direction,

            "movement_score": round(movement_score, 2),

            "alternating_steps": alternating_steps,

            "left_leg_movement": round(left_movement, 4),

            "right_leg_movement": round(right_movement, 4),

            "left_knee_change": round(left_knee_change, 2),

            "right_knee_change": round(right_knee_change, 2),

            "horizontal_change": round(horizontal_change, 4),

            "body_scale_change": round(body_scale_change, 4),

            "shoulder_width_change": round(
                shoulder_width_change, 4
            ),

            "depth_change": round(depth_change, 4),

            "separation_change": round(separation_change, 4),

            "vertical_alternations": vertical_alternations,

            "left_vertical_reversals": left_vertical_reversals,

            "right_vertical_reversals": right_vertical_reversals,

            "left_foot_lift": round(left_foot_lift, 4),

            "right_foot_lift": round(right_foot_lift, 4),

            "individual_alternation": individual_alternation

        }

    # =====================================
    # 23. FALL DETECTION
    # =====================================

    def analyze_fall(self, landmarks):

        now = time.monotonic()

        result = {
            "fall_detected": False,
            "fall_state": self.fall_state,
            "body_angle": 0.0,
            "vertical_drop": 0.0,
            "fall_alert": self.fall_alert
        }

        # =====================================
        # 23.1 VALIDATE REQUIRED LANDMARKS
        # =====================================

        required = [11, 12, 23, 24]

        if not self.valid_landmarks(
            landmarks,
            required=required
        ):
            return result

        # =====================================
        # 23.2 CALCULATE BODY CENTER
        # =====================================

        shoulder_x = (
            landmarks[11].x + landmarks[12].x
        ) / 2

        shoulder_y = (
            landmarks[11].y + landmarks[12].y
        ) / 2

        hip_x = (
            landmarks[23].x + landmarks[24].x
        ) / 2

        hip_y = (
            landmarks[23].y + landmarks[24].y
        ) / 2

        # =====================================
        # 23.3 CALCULATE BODY ANGLE
        # =====================================

        dx = shoulder_x - hip_x
        dy = shoulder_y - hip_y

        body_angle = math.degrees(
            math.atan2(
                abs(dx),
                abs(dy) + 1e-8
            )
        )

        # =====================================
        # 23.4 STORE MOVEMENT HISTORY
        # =====================================

        self.fall_history.append({
            "time": now,
            "hip_y": hip_y,
            "body_angle": body_angle
        })

        # =====================================
        # 23.5 MEASURE VERTICAL DROP
        # =====================================

        previous_frames = [
            item for item in self.fall_history
            if now - item["time"]
            >= self.fall_detection_window
        ]

        vertical_drop = 0.0

        if previous_frames:

            previous = previous_frames[-1]

            vertical_drop = (
                hip_y - previous["hip_y"]
            )

        # =====================================
        # 23.6 DETECT SUDDEN DOWNWARD MOVEMENT
        # =====================================

        sudden_drop = (
            vertical_drop >= self.fall_drop_threshold
        )

        horizontal_body = (
            body_angle >= self.fall_angle_threshold
        )

        if sudden_drop:

            self.fall_recent_drop_time = now

            self.fall_state = "Possible Fall"

        # =====================================
        # 23.7 CHECK RECENT DOWNWARD MOVEMENT
        # =====================================

        recent_drop = (
            self.fall_recent_drop_time is not None
            and now - self.fall_recent_drop_time
            <= self.fall_candidate_timeout
        )

        # =====================================
        # 23.8 CONFIRM HORIZONTAL BODY POSITION
        # =====================================

        if recent_drop and horizontal_body:

            if self.fall_candidate_since is None:

                self.fall_candidate_since = now

                self.fall_state = "Possible Fall"

        # =====================================
        # 23.9 CONFIRM FALL
        # =====================================

        if (
            horizontal_body
            and self.fall_candidate_since is not None
        ):

            elapsed = (
                now - self.fall_candidate_since
            )

            if elapsed >= self.fall_confirmation_time:

                self.fall_state = "Fall Detected"

                self.fall_alert = True

                if self.fall_detected_since is None:

                    self.fall_detected_since = now

        # =====================================
        # 23.10 EXPIRE UNCONFIRMED CANDIDATE
        # =====================================

        if (
            self.fall_recent_drop_time is not None
            and not recent_drop
            and self.fall_state != "Fall Detected"
        ):

            self.fall_recent_drop_time = None

            self.fall_candidate_since = None

            self.fall_state = "Normal"

        # =====================================
        # 23.11 RESET WHEN PERSON RETURNS UPRIGHT
        # =====================================

        if body_angle < self.fall_reset_angle:

            self.fall_candidate_since = None

            self.fall_detected_since = None

            self.fall_recent_drop_time = None

            self.fall_state = "Normal"

            self.fall_alert = False

        # =====================================
        # 23.12 RETURN FALL RESULTS
        # =====================================

        result.update({

            "fall_detected": (
                self.fall_state == "Fall Detected"
            ),

            "fall_state": self.fall_state,

            "body_angle": round(body_angle, 2),

            "vertical_drop": round(vertical_drop, 4),

            "fall_alert": self.fall_alert

        })

        return result
