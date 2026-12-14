
import math


class MovementAnalyzer:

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
