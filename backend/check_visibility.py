import time

from app.vision.camera import Camera
from app.vision.pose_detector import PoseDetector

camera = Camera()
detector = PoseDetector()

print("Stand 2-3 metres back, facing the camera, feet visible. Running for 10 seconds...")

start = time.time()
try:
    while time.time() - start < 10:
        frame = camera.get_frame()
        if frame is None:
            break

        det = detector.detect_all(frame)
        people = det["pose_landmarks"] or []
        worlds = det["pose_world_landmarks"] or []

        if not people:
            print("No person detected")
            time.sleep(0.5)
            continue

        p = people[0]
        w = worlds[0] if worlds else None

        vis_2d = {i: round(p[i].visibility, 2) for i in (11, 12, 23, 24, 25, 26, 27, 28)}
        vis_3d = (
            {i: round(w[i].visibility, 2) for i in (23, 24, 25, 26, 27, 28)}
            if w else "no 3D"
        )

        print("2D:", vis_2d)
        print("3D:", vis_3d)
        time.sleep(0.5)

finally:
    camera.release()
    detector.close()