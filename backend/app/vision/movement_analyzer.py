import math
import time
from collections import deque

class MovementAnalyzer:

    def __init__(self):
        self.angle_history = deque(maxlen=7)

        self.current_movement = "Other"

        self.candidate_state = None
        self.candidate_since = None

        self.previous_left_ankle = None
        self.previous_right_ankle = None

        self.walking_history = deque(maxlen=45)

    # =====================================
    # 1. 3D ANGLE CALCULATION
    # =====================================
  
    def calculate_angle_3d(self, point_a, point_b, point_c):
        """
        Calculate a joint angle using 3D coordinates.
        Uses X, Y and Z coordinates.
        """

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
            sum(b * b for b in vector_2)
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
        """
        Analyze left and right hip angles in 3D.
        """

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
        """
        Estimate trunk inclination relative to vertical.

        Uses the shoulder midpoint and hip midpoint.
        """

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

        # Vector from hips to shoulders
        dx = shoulder_x - hip_x
        dy = shoulder_y - hip_y
        dz = shoulder_z - hip_z

        # Estimated deviation from vertical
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



    def analyze_trunk_direction(self, landmarks):
        """
        Estimate trunk movement direction in 3D.

        Returns forward/backward and left/right
        inclination angles.
        """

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

        # Forward/backward inclination
        forward_backward = math.degrees(
            math.atan2(dz, abs(dy))
        )

        # Left/right inclination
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



    def analyze_body_rotation(self, landmarks):
        """
        Estimate shoulder and hip rotation
        using 3D landmark coordinates.
        """

        left_shoulder = landmarks[11]
        right_shoulder = landmarks[12]

        left_hip = landmarks[23]
        right_hip = landmarks[24]

        # Shoulder line direction
        shoulder_dx = (
            right_shoulder.x - left_shoulder.x
        )

        shoulder_dz = (
            right_shoulder.z - left_shoulder.z
        )

        shoulder_rotation = math.degrees(
            math.atan2(shoulder_dz, shoulder_dx)
        )

        # Hip line direction
        hip_dx = right_hip.x - left_hip.x
        hip_dz = right_hip.z - left_hip.z

        hip_rotation = math.degrees(
            math.atan2(hip_dz, hip_dx)
        )

        # Relative rotation difference
        rotation_difference = (
            shoulder_rotation - hip_rotation
        )

        # Normalize to -180 through 180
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
    # 4. ORIGINAL 2D HIP ANALYSIS
    # =====================================

    def analyze_hip(self, landmarks):
        """
        Analyze left and right hip angles in 2D.
        """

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
    # 5. ORIGINAL 2D ANGLE CALCULATION
    # =====================================

    def calculate_angle(self, point_a, point_b, point_c):
        """
        Calculate the angle at point_b using X and Y.
        """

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
    # 6. ORIGINAL 2D KNEE ANALYSIS
    # =====================================

    def analyze_knee(self, landmarks):
        """
        Analyze left and right knee angles in 2D.
        """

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

    def analyze_knee_3d(self, landmarks):
        """
        Analyze left and right knee angles in 3D.
        """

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


    # ==========================================
    # STANDING DETECTION
    # ==========================================

    
    
    
    def detect_standing(self, landmarks):
        """
        Classify three basic postures:
        Standing, Sitting, and Other.

        Uses 3D angles, smoothing and time confirmation.
        """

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

        # Smooth measurements across recent frames
        self.angle_history.append(angles)

        averaged = [
            sum(frame[i] for frame in self.angle_history)
            / len(self.angle_history)
            for i in range(5)
        ]

        left_hip, right_hip, left_knee, right_knee, trunk = averaged

        # =====================================
        # STANDING CLASSIFICATION
        # =====================================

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

        # =====================================
        # SITTING CLASSIFICATION
        # =====================================

        sitting = (
            55 <= left_hip <= 120 and
            55 <= right_hip <= 120 and
            55 <= left_knee <= 130 and
            55 <= right_knee <= 130 and
            trunk <= 50
        )

        # =====================================
        # DETERMINE POSTURE
        # =====================================

        if standing:
            detected_movement = "Standing"

        elif sitting:
            detected_movement = "Sitting"

        else:
            detected_movement = "Other"

        # =====================================
        # TIME-BASED CONFIRMATION
        # =====================================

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


 #  =====================================

    
    
    def analyze_walking(self, landmarks):
        """
        Experimental 3D walking detection.

        Considers:
        - X: left/right ankle movement
        - Y: vertical ankle movement
        - Z: forward/backward ankle movement
        - Left and right knee angle changes
        - Repeated alternating leg movement
        """

        required_points = [23, 24, 25, 26, 27, 28]

        for index in required_points:
            if getattr(landmarks[index], "visibility", 1.0) < 0.5:
                self.walking_history.clear()
                return {
                    "is_walking": False,
                    "movement_score": 0.0
                }

        # Calculate the 3D midpoint of the hips
        hip_x = (landmarks[23].x + landmarks[24].x) / 2
        hip_y = (landmarks[23].y + landmarks[24].y) / 2
        hip_z = (landmarks[23].z + landmarks[24].z) / 2

        # Get ankle positions relative to the hip midpoint
        left_ankle = (
            landmarks[27].x - hip_x,
            landmarks[27].y - hip_y,
            landmarks[27].z - hip_z
        )

        right_ankle = (
            landmarks[28].x - hip_x,
            landmarks[28].y - hip_y,
            landmarks[28].z - hip_z
        )

        # Calculate knee angles in 3D
        def angle_3d(a, b, c):
            ba = (a.x - b.x, a.y - b.y, a.z - b.z)
            bc = (c.x - b.x, c.y - b.y, c.z - b.z)

            dot = sum(ba[i] * bc[i] for i in range(3))

            mag_ba = math.sqrt(sum(v * v for v in ba))
            mag_bc = math.sqrt(sum(v * v for v in bc))

            if mag_ba == 0 or mag_bc == 0:
                return 0.0

            cosine = max(-1.0, min(1.0, dot / (mag_ba * mag_bc)))

            return math.degrees(math.acos(cosine))

        left_knee = angle_3d(
            landmarks[23], landmarks[25], landmarks[27]
        )

        right_knee = angle_3d(
            landmarks[24], landmarks[26], landmarks[28]
        )

        # Difference in ankle height: alternating step indicator
        step_signal = left_ankle[1] - right_ankle[1]

        self.walking_history.append({
            "signal": step_signal,
            "left": left_ankle,
            "right": right_ankle,
            "left_knee": left_knee,
            "right_knee": right_knee
        })

        if len(self.walking_history) < 30:
            return {
                "is_walking": False,
                "movement_score": 0.0
            }

        history = list(self.walking_history)

        # Check repeated alternating ankle-height changes
        signs = []

        for item in history:
            signal = item["signal"]

            if signal > 0.015:
                signs.append(1)
            elif signal < -0.015:
                signs.append(-1)

        transitions = sum(
            signs[i] != signs[i - 1]
            for i in range(1, len(signs))
        )

        # Calculate movement range in all three dimensions
        def movement_range(key):
            positions = [item[key] for item in history]

            ranges = [
                max(p[i] for p in positions) -
                min(p[i] for p in positions)
                for i in range(3)
            ]

            return math.sqrt(sum(v * v for v in ranges))

        left_movement = movement_range("left")
        right_movement = movement_range("right")

        # Check whether both knees are participating
        left_knee_range = (
            max(item["left_knee"] for item in history) -
            min(item["left_knee"] for item in history)
        )

        right_knee_range = (
            max(item["right_knee"] for item in history) -
            min(item["right_knee"] for item in history)
        )

        # Require repeated alternating movement from both legs
        is_walking = (
            transitions >= 3
            and left_movement > 0.035
            and right_movement > 0.035
            and left_knee_range > 8
            and right_knee_range > 8
        )

        movement_score = (
            left_movement + right_movement
        ) / 2

        return {
            "is_walking": is_walking,
            "movement_score": round(movement_score, 4),
            "alternating_steps": transitions,
            "left_knee_change": round(left_knee_range, 2),
            "right_knee_change": round(right_knee_range, 2)
        }
