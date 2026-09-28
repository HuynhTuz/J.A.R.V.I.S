from pathlib import Path
import math
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = str(BASE_DIR / "models" / "hand_landmarker.task")

# 21 Khớp ngón tay chuẩn
HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),        # Thumb
    (0, 5), (5, 6), (6, 7), (7, 8),        # Index
    (5, 9), (9, 10), (10, 11), (11, 12),   # Middle
    (9, 13), (13, 14), (14, 15), (15, 16), # Ring
    (13, 17), (17, 18), (18, 19), (19, 20),# Pinky
    (0, 17)                                # Palm Base
]

class HandHUDController:
    def __init__(self):
        base_options = python.BaseOptions(model_asset_path=MODEL_PATH)
        options = vision.HandLandmarkerOptions(
            base_options=base_options,
            num_hands=1,
            min_hand_detection_confidence=0.7,
            min_tracking_confidence=0.7
        )
        self.detector = vision.HandLandmarker.create_from_options(options)
        self.prev_x = None

    def calculate_distance(self, p1, p2, w, h):
        x1, y1 = int(p1.x * w), int(p1.y * h)
        x2, y2 = int(p2.x * w), int(p2.y * h)
        return math.hypot(x2 - x1, y2 - y1), ((x1 + x2) // 2, (y1 + y2) // 2)

    def process(self, frame):
        h, w, _ = frame.shape
        # Chuyển đổi khung hình sang chuẩn mp.Image
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame)
        detection_result = self.detector.detect(mp_image)

        gesture_data = {
            "hand_detected": False,
            "center": (w // 2, h // 2),
            "is_pinching": False,
            "swipe": None,
            "pinch_pos": (0, 0),
            "landmarks": None
        }

        if detection_result.hand_landmarks:
            gesture_data["hand_detected"] = True
            hand = detection_result.hand_landmarks[0]
            gesture_data["landmarks"] = hand

            wrist = hand[0]
            thumb_tip = hand[4]
            index_tip = hand[8]

            cx, cy = int(index_tip.x * w), int(index_tip.y * h)
            gesture_data["center"] = (cx, cy)

            # Cử chỉ chụm ngón (Pinch)
            dist, center_pinch = self.calculate_distance(index_tip, thumb_tip, w, h)
            gesture_data["pinch_pos"] = center_pinch
            if dist < 45:
                gesture_data["is_pinching"] = True

            # Cử chỉ vuốt ngang (Swipe)
            cur_x = int(wrist.x * w)
            if self.prev_x is not None:
                dx = cur_x - self.prev_x
                if dx > 40:
                    gesture_data["swipe"] = "RIGHT"
                elif dx < -40:
                    gesture_data["swipe"] = "LEFT"
            self.prev_x = cur_x

        return gesture_data