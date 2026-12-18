
import math
import time
from collections import deque


class MovementAnalyzer:

    def __init__(self):

        # 1. POSTURE HISTORY
        self.angle_history = deque(maxlen=5)
        self.current_movement = "Other"
        self.candidate_state = None
        self.candidate_since = None
        self.posture_debounce = 0.45

        # 2. WALKING HISTORY
        self.walking_history = deque(maxlen=45)
        self.current_walking_direction = "Stationary"
        self.walking_warmup = 12
        self.walking_window = 30

        # 3. WALKING THRESHOLDS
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
        self.forward_scale_threshold = 0.045
        self.backward_scale_threshold = -0.045
        self.forward_depth_threshold = -0.055
        self.backward_depth_threshold = 0.055
        self.horizontal_direction_threshold = 0.055

        # 4. LANDMARK SETTINGS
        self.visibility_threshold = 0.25

        # 5. MOVEMENT FILTER SETTINGS
        self.reversal_threshold = 0.012
        self.minimum_body_height = 0.03
        self.direction_confidence_margin = 1.15
        self.location_change_threshold = 0.12
        self.in_place_knee_threshold = 9.0
        self.minimum_foot_lift = 0.025
        self.minimum_foot_alternation = 2
        self.minimum_in_place_knee_change = 6.0
        self.minimum_apparent_height_change = 0.045
        self.minimum_shoulder_width_change = 0.025
        self.current_activity = "Stationary"

        # =====================================
        # 6. FALL DETECTION SETTINGS
        # =====================================

        self.fall_history = deque(maxlen=600)

        self.fall_angle_smoothing = deque(maxlen=5)
        self.fall_hip_smoothing = deque(maxlen=5)

        self.fall_state = "Normal"
        self.fall_alert = False
        self.fall_type = "None"

        # Body angle
        self.fall_angle_threshold = 55.0
        self.fall_reset_angle = 35.0

        # Quick fall
        self.fall_detection_window = 0.8
        self.fall_drop_threshold = 0.10

        # Slow fall
        self.slow_fall_window = 3.0
        self.slow_fall_drop_threshold = 0.12
        self.slow_fall_min_duration = 1.2

        # Collapse
        self.collapse_window = 0.8
        self.collapse_angle_change = 35.0
        self.collapse_drop_threshold = 0.025

        # Confirmation
        self.fall_confirmation_time = 0.8
        self.fall_candidate_timeout = 3.0

        # Candidate tracking
        self.fall_candidate_since = None
        self.fall_candidate_type = None
        self.fall_detected_since = None

        # Candidate cancellation debounce
        self.fall_candidate_upright_since = None
        self.fall_candidate_cancel_time = 0.45

        # Recovery debounce
        self.fall_recovery_since = None
        self.fall_recovery_time = 0.8

        # Upright reference calibration
        self.upright_hip_history = deque(maxlen=90)
        self.upright_hip_y = None
        self.upright_angle = None

        # Descent tracking
        self.descent_started_at = None
        self.descent_start_hip_y = None

        # Invalid landmark handling
        self.last_valid_fall_time = None
        self.invalid_landmark_timeout = 2.0

        # History duration
        self.fall_history_duration = 5.0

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

            return round(math.degrees(math.acos(cosine)), 2)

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

            return round(math.degrees(math.acos(cosine)), 2)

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
                "shoulder_rotation": round(shoulder_rotation, 2),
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

        if not self.valid_landmarks(landmarks, required=required):
            result = self.empty_walking_result("Detecting")
            result["activity"] = "Detecting"
            return result

        hip_x = (landmarks[23].x + landmarks[24].x) / 2
        hip_y = (landmarks[23].y + landmarks[24].y) / 2
        hip_z = (landmarks[23].z + landmarks[24].z) / 2

        body_indices = [11, 12, 23, 24, 25, 26, 27, 28]

        body_y_values = [landmarks[i].y for i in body_indices]
        body_x_values = [landmarks[i].x for i in body_indices]

        apparent_height = max(body_y_values) - min(body_y_values)
        apparent_width = max(body_x_values) - min(body_x_values)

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

        left_knee = self.calculate_angle(
            landmarks[23], landmarks[25], landmarks[27]
        )

        right_knee = self.calculate_angle(
            landmarks[24], landmarks[26], landmarks[28]
        )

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

        left_knee_change = self.coordinate_range([
            item["left_knee"] for item in history
        ])

        right_knee_change = self.coordinate_range([
            item["right_knee"] for item in history
        ])

        maximum_knee_change = max(
            left_knee_change, right_knee_change
        )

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

        left_foot_y = [item["left"][1] for item in history]
        right_foot_y = [item["right"][1] for item in history]

        vertical_separation = [
            left - right
            for left, right in zip(left_foot_y, right_foot_y)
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
            1 for left, right in zip(left_foot_y, right_foot_y)
            if left < right
        )

        right_higher_count = (
            len(vertical_separation) - left_higher_count
        )

        has_both_leg_phases = (
            left_higher_count >= 3
            and right_higher_count >= 3
        )

        endpoint_count = min(6, len(history))

        first_frames = history[:endpoint_count]
        last_frames = history[-endpoint_count:]

        def average_value(frames, key):
            return sum(item[key] for item in frames) / len(frames)

        first_center_x = average_value(first_frames, "center_x")
        last_center_x = average_value(last_frames, "center_x")

        first_center_z = average_value(first_frames, "center_z")
        last_center_z = average_value(last_frames, "center_z")

        first_body_height = average_value(first_frames, "body_height")
        last_body_height = average_value(last_frames, "body_height")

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

        direction = "Stationary"

        if is_walking:

            horizontal_movement = (
                abs(horizontal_change)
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
                    "Right" if horizontal_change > 0 else "Left"
                )
            elif approaching:
                direction = "Forward"
            elif moving_away:
                direction = "Backward"
            elif in_place_walking or has_alternating_steps:
                direction = "In Place"

        if not is_walking:
            activity = "Stationary"
        elif direction == "In Place":
            activity = "Walking in Place"
        else:
            activity = "Walking"

        self.current_walking_direction = direction
        self.current_activity = activity

        movement_score = (
            average_leg_movement * 250
            + maximum_knee_change * 0.8
            + alternating_steps * 4
        )

        movement_score = min(100.0, movement_score)

        if not is_walking:
            movement_score = 0.0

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
    # 23. FALL DETECTION HELPERS
    # =====================================

    @staticmethod
    def median_value(values):

        if not values:
            return 0.0

        ordered = sorted(values)
        middle = len(ordered) // 2

        if len(ordered) % 2:
            return ordered[middle]

        return (
            ordered[middle - 1] + ordered[middle]
        ) / 2

    def get_fall_previous_frame(self, now, window):

        candidates = [
            item for item in self.fall_history
            if item["time"] <= now - window
        ]

        if not candidates:
            return None

        return candidates[-1]

    def reset_fall_candidate(self):

        self.fall_candidate_since = None
        self.fall_candidate_type = None
        self.fall_candidate_upright_since = None

        if self.fall_state == "Possible Fall":
            self.fall_state = "Normal"

    def reset_fall_tracking(self, clear_baseline=False):

        self.fall_history.clear()
        self.fall_angle_smoothing.clear()
        self.fall_hip_smoothing.clear()

        self.reset_fall_candidate()

        self.descent_started_at = None
        self.descent_start_hip_y = None

        self.fall_recovery_since = None

        if clear_baseline:
            self.upright_hip_history.clear()
            self.upright_hip_y = None
            self.upright_angle = None

    # =====================================
    # 24. FALL DETECTION
    # =====================================

    def analyze_fall(self, landmarks):

        now = time.monotonic()

        result = {
            "fall_detected": self.fall_state == "Fall Detected",
            "fall_state": self.fall_state,
            "fall_type": self.fall_type,
            "body_angle": 0.0,
            "vertical_drop": 0.0,
            "fall_alert": self.fall_alert,
            "baseline_drop": 0.0,
            "gradual_drop": 0.0,
            "angle_change": 0.0,
            "descent_duration": 0.0,
            "detection_status": "Waiting for valid landmarks"
        }

        required = [11, 12, 23, 24]

        # ---------------------------------
        # 1. VALIDATE LANDMARKS
        # ---------------------------------

        if not self.valid_landmarks(
            landmarks,
            required=required
        ):

            if self.last_valid_fall_time is not None:

                invalid_duration = (
                    now - self.last_valid_fall_time
                )

                if (
                    invalid_duration >= self.invalid_landmark_timeout
                    and self.fall_state != "Fall Detected"
                ):
                    self.reset_fall_tracking(
                        clear_baseline=True
                    )

            result.update({
                "fall_detected": self.fall_state == "Fall Detected",
                "fall_state": self.fall_state,
                "fall_type": self.fall_type,
                "fall_alert": self.fall_alert,
                "detection_status": "Landmarks unavailable"
            })

            return result

        self.last_valid_fall_time = now

        # ---------------------------------
        # 2. CALCULATE BODY CENTER
        # ---------------------------------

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

        # ---------------------------------
        # 3. CALCULATE BODY ANGLE
        # ---------------------------------

        dx = shoulder_x - hip_x
        dy = shoulder_y - hip_y

        raw_body_angle = math.degrees(
            math.atan2(
                abs(dx),
                abs(dy) + 1e-8
            )
        )

        # ---------------------------------
        # 4. SMOOTH MEASUREMENTS
        # ---------------------------------

        self.fall_angle_smoothing.append(raw_body_angle)
        self.fall_hip_smoothing.append(hip_y)

        body_angle = sum(
            self.fall_angle_smoothing
        ) / len(self.fall_angle_smoothing)

        smoothed_hip_y = sum(
            self.fall_hip_smoothing
        ) / len(self.fall_hip_smoothing)

        horizontal_body = (
            body_angle >= self.fall_angle_threshold
        )

        upright_body = (
            body_angle < self.fall_reset_angle
        )

        # ---------------------------------
        # 5. STORE TIME-BASED HISTORY
        # ---------------------------------

        self.fall_history.append({
            "time": now,
            "hip_y": smoothed_hip_y,
            "body_angle": body_angle
        })

        while (
            self.fall_history
            and now - self.fall_history[0]["time"]
            > self.fall_history_duration
        ):
            self.fall_history.popleft()

        # ---------------------------------
        # 6. CALIBRATE UPRIGHT BASELINE
        # ---------------------------------

        if (
            body_angle < 25.0
            and self.fall_state == "Normal"
            and self.fall_candidate_since is None
        ):

            self.upright_hip_history.append(
                smoothed_hip_y
            )

            if len(self.upright_hip_history) >= 5:

                self.upright_hip_y = self.median_value(
                    list(self.upright_hip_history)
                )

                self.upright_angle = body_angle

        baseline_drop = 0.0

        if self.upright_hip_y is not None:
            baseline_drop = (
                smoothed_hip_y - self.upright_hip_y
            )

        # ---------------------------------
        # 7. TRACK DESCENT
        # ---------------------------------

        descending = (
            baseline_drop >= 0.035
            or body_angle >= 30.0
        )

        if descending:

            if self.descent_started_at is None:
                self.descent_started_at = now
                self.descent_start_hip_y = smoothed_hip_y

        elif upright_body:

            self.descent_started_at = None
            self.descent_start_hip_y = None

        descent_duration = 0.0

        if self.descent_started_at is not None:
            descent_duration = (
                now - self.descent_started_at
            )

        descent_drop = 0.0

        if self.descent_start_hip_y is not None:
            descent_drop = (
                smoothed_hip_y - self.descent_start_hip_y
            )

        # ---------------------------------
        # 8. QUICK FALL DETECTION
        # ---------------------------------

        quick_previous = self.get_fall_previous_frame(
            now,
            self.fall_detection_window
        )

        vertical_drop = 0.0

        if quick_previous is not None:
            vertical_drop = (
                smoothed_hip_y - quick_previous["hip_y"]
            )

        quick_fall = (
            quick_previous is not None
            and vertical_drop >= self.fall_drop_threshold
            and horizontal_body
            and baseline_drop >= 0.04
        )

        # ---------------------------------
        # 9. SLOW FALL DETECTION
        # ---------------------------------

        slow_previous = self.get_fall_previous_frame(
            now,
            self.slow_fall_window
        )

        gradual_drop = 0.0

        if slow_previous is not None:
            gradual_drop = (
                smoothed_hip_y - slow_previous["hip_y"]
            )

        slow_fall = (
            slow_previous is not None
            and horizontal_body
            and gradual_drop >= self.slow_fall_drop_threshold
            and baseline_drop >= self.slow_fall_drop_threshold
            and descent_duration >= self.slow_fall_min_duration
            and not quick_fall
        )

        # ---------------------------------
        # 10. COLLAPSE DETECTION
        # ---------------------------------

        collapse_previous = self.get_fall_previous_frame(
            now,
            self.collapse_window
        )

        angle_change = 0.0
        collapse_drop = 0.0
        collapse = False

        if collapse_previous is not None:

            angle_change = (
                body_angle - collapse_previous["body_angle"]
            )

            collapse_drop = (
                smoothed_hip_y - collapse_previous["hip_y"]
            )

            collapse = (
                angle_change >= self.collapse_angle_change
                and horizontal_body
                and (
                    collapse_drop >= self.collapse_drop_threshold
                    or baseline_drop >= self.collapse_drop_threshold
                )
                and not quick_fall
            )

        # ---------------------------------
        # 11. CLASSIFY FALL PATTERN
        # ---------------------------------

        detected_type = None

        if quick_fall:
            detected_type = "Quick Fall"

        elif collapse:
            detected_type = "Collapse"

        elif slow_fall:
            detected_type = "Slow Fall"

        # ---------------------------------
        # 12. START OR UPDATE CANDIDATE
        # ---------------------------------

        if detected_type is not None:

            if self.fall_candidate_since is None:

                self.fall_candidate_since = now
                self.fall_candidate_type = detected_type
                self.fall_state = "Possible Fall"
                self.fall_candidate_upright_since = None

            elif self.fall_state != "Fall Detected":

                priority = {
                    "Slow Fall": 1,
                    "Collapse": 2,
                    "Quick Fall": 3
                }

                current_priority = priority.get(
                    self.fall_candidate_type, 0
                )

                new_priority = priority.get(
                    detected_type, 0
                )

                if new_priority > current_priority:
                    self.fall_candidate_type = detected_type

        # ---------------------------------
        # 13. CONFIRM POSSIBLE FALL
        # ---------------------------------

        if self.fall_candidate_since is not None:

            candidate_duration = (
                now - self.fall_candidate_since
            )

            # A brief angle fluctuation should not cancel
            # a candidate immediately.
            if upright_body and baseline_drop < 0.035:

                if self.fall_candidate_upright_since is None:
                    self.fall_candidate_upright_since = now

                elif (
                    now - self.fall_candidate_upright_since
                    >= self.fall_candidate_cancel_time
                    and self.fall_state != "Fall Detected"
                ):
                    self.reset_fall_candidate()

            else:
                self.fall_candidate_upright_since = None

            # Confirm only when the person remains in a
            # low/horizontal posture with a measurable drop.
            if (
                self.fall_candidate_since is not None
                and horizontal_body
                and baseline_drop >= 0.035
                and candidate_duration >= self.fall_confirmation_time
            ):

                self.fall_state = "Fall Detected"

                self.fall_type = (
                    self.fall_candidate_type or "Unknown"
                )

                self.fall_alert = True

                if self.fall_detected_since is None:
                    self.fall_detected_since = now

        # ---------------------------------
        # 14. EXPIRE UNCONFIRMED CANDIDATE
        # ---------------------------------

        if (
            self.fall_candidate_since is not None
            and self.fall_state != "Fall Detected"
        ):

            candidate_duration = (
                now - self.fall_candidate_since
            )

            if candidate_duration > self.fall_candidate_timeout:
                self.reset_fall_candidate()

        # ---------------------------------
        # 15. RECOVERY DETECTION
        # ---------------------------------

        if self.fall_state == "Fall Detected":

            if upright_body and baseline_drop < 0.05:

                if self.fall_recovery_since is None:
                    self.fall_recovery_since = now

                elif (
                    now - self.fall_recovery_since
                    >= self.fall_recovery_time
                ):

                    self.fall_state = "Normal"
                    self.fall_alert = False
                    self.fall_type = "None"

                    self.fall_candidate_since = None
                    self.fall_candidate_type = None
                    self.fall_detected_since = None

                    self.fall_candidate_upright_since = None
                    self.fall_recovery_since = None

                    self.descent_started_at = None
                    self.descent_start_hip_y = None

                    self.upright_hip_history.clear()
                    self.upright_hip_history.append(
                        smoothed_hip_y
                    )

                    self.upright_hip_y = smoothed_hip_y
                    self.upright_angle = body_angle

            else:
                self.fall_recovery_since = None

        elif (
            self.fall_state == "Possible Fall"
            and upright_body
            and baseline_drop < 0.035
            and self.fall_candidate_upright_since is not None
            and now - self.fall_candidate_upright_since
            >= self.fall_candidate_cancel_time
        ):

            self.reset_fall_candidate()

            self.descent_started_at = None
            self.descent_start_hip_y = None

            self.upright_hip_y = smoothed_hip_y

        # ---------------------------------
        # 16. BUILD FINAL RESULT
        # ---------------------------------

        displayed_type = "None"

        if self.fall_state == "Fall Detected":
            displayed_type = self.fall_type

        elif self.fall_candidate_type is not None:
            displayed_type = self.fall_candidate_type

        if self.fall_state == "Fall Detected":
            detection_status = "Confirmed fall"

        elif self.fall_state == "Possible Fall":
            detection_status = "Checking possible fall"

        elif self.descent_started_at is not None:
            detection_status = "Tracking descent"

        else:
            detection_status = "Monitoring"

        result.update({
            "fall_detected": (
                self.fall_state == "Fall Detected"
            ),
            "fall_state": self.fall_state,
            "fall_type": displayed_type,
            "body_angle": round(body_angle, 2),
            "vertical_drop": round(vertical_drop, 4),
            "fall_alert": self.fall_alert,
            "baseline_drop": round(baseline_drop, 4),
            "gradual_drop": round(gradual_drop, 4),
            "angle_change": round(angle_change, 2),
            "descent_duration": round(descent_duration, 2),
            "detection_status": detection_status
        })

        return result
