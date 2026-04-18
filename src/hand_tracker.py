"""
hand_tracker.py
---------------
Hand landmark detection using the MediaPipe Tasks API.
Includes unified TS-style finger state tracking (0,1,0,0,0) and bounding box logic.
"""

import math
import os
import cv2
import numpy as np
import urllib.request
import mediapipe as mp
from mediapipe.tasks.python.vision import (
    HandLandmarker,
    HandLandmarkerOptions,
    RunningMode,
)
from mediapipe.tasks.python import BaseOptions

MODEL_PATH = "hand_landmarker.task"


class HandTracker:
    def __init__(
        self, max_hands=1, detection_confidence=0.75, tracking_confidence=0.75
    ):
        if not os.path.exists(MODEL_PATH):
            raise FileNotFoundError(f"Model {MODEL_PATH} not found.")

        base_options = BaseOptions(model_asset_path=MODEL_PATH)
        options = HandLandmarkerOptions(
            base_options=base_options,
            running_mode=RunningMode.VIDEO,
            num_hands=max_hands,
            min_hand_detection_confidence=detection_confidence,
            min_hand_presence_confidence=tracking_confidence,
            min_tracking_confidence=tracking_confidence,
        )
        self.landmarker = HandLandmarker.create_from_options(options)

        # Hand landmark indices
        self.THUMB_TIP = 4
        self.INDEX_TIP = 8
        self.MIDDLE_TIP = 12
        self.RING_TIP = 16
        self.PINKY_TIP = 20

    def process_frame(self, frame_rgb: np.ndarray, timestamp_ms: int):
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame_rgb)
        return self.landmarker.detect_for_video(mp_image, timestamp_ms)

    def close(self):
        self.landmarker.close()

    # ── Geometry ─────────────────────────────────────────────────────────────

    def get_point_mirrored(self, landmarks, idx: int, w: int, h: int) -> tuple:
        lm = landmarks[idx]
        return (int(w - (lm.x * w)), int(lm.y * h))

    def get_index_finger_point(self, landmarks, w, h):
        return self.get_point_mirrored(landmarks, self.INDEX_TIP, w, h)

    def get_thumb_finger_point(self, landmarks, w, h):
        return self.get_point_mirrored(landmarks, self.THUMB_TIP, w, h)

    def get_pinch_distance(self, p1: tuple, p2: tuple) -> float:
        return math.hypot(p2[0] - p1[0], p2[1] - p1[1])

    # ── TS-Based Unified Gesture Logic ───────────────────────────────────────

    def fingers_up(self, landmarks, handedness: str) -> list[int]:
        """Returns [Thumb, Index, Middle, Ring, Pinky] as 0 (down) or 1 (up)"""
        fingers = []
        tip_ids = [4, 8, 12, 16, 20]

        # 1. Thumb
        # Compare tip(4) to IP(3)
        if handedness == "Right":
            if landmarks[tip_ids[0]].x < landmarks[tip_ids[0] - 1].x:
                fingers.append(0)
            else:
                fingers.append(1)
        else:  # Left
            if landmarks[tip_ids[0]].x > landmarks[tip_ids[0] - 1].x:
                fingers.append(0)
            else:
                fingers.append(1)

        # 2. Other four fingers
        for i in range(1, 5):
            # Compare tip to PIP joint (tip.y < PIP.y implies finger is UP)
            if landmarks[tip_ids[i]].y < landmarks[tip_ids[i] - 2].y:
                fingers.append(1)
            else:
                fingers.append(0)

        return fingers

    def get_gesture_state(self, landmarks, handedness: str) -> str:
        """Categorize gesture based on unified finger array mapping"""
        fingers = self.fingers_up(landmarks, handedness)
        finger_str = ",".join(map(str, fingers))

        gesture_map = {
            "0,1,0,0,0": "INDEX_UP",  # Pinch ready / Moving cursor
            "1,1,0,0,0": "INDEX_UP",  # Thumb extended, still index up
            "0,0,0,0,0": "FIST",  # Used for muting or double tap clicks
            "1,0,0,0,0": "FIST",  # Thumb out but fingers closed = fist
            "1,1,1,1,1": "OPEN_HAND",  # 5 Fingers UP (Pause/Resume)
            "0,1,1,1,1": "OPEN_HAND",  # Fallback if thumb tucks slightly
        }
        return gesture_map.get(finger_str, "OTHER")

    # ── Boundary Box Logic ───────────────────────────────────────────────────

    def is_hand_in_boundary(self, landmarks, w: int, h: int, bbox: tuple) -> bool:
        """
        Check if palm center (Mid MCP) is inside the tracking boundary.
        bbox is (left, top, width, height) in absolute pixels matching the flipped UI frame.
        """
        if bbox is None:
            return True

        palm_center = landmarks[9]
        mirrored_palm_x = w - (palm_center.x * w)
        palm_y = palm_center.y * h

        bx, by, bw, bh = bbox
        return (bx <= mirrored_palm_x <= bx + bw) and (by <= palm_y <= by + bh)

    # ── Volume Mapping ───────────────────────────────────────────────────────

    def map_distance_to_volume(
        self, dist_px: float, min_px: float = 25.0, max_px: float = 230.0
    ) -> float:
        clamped = max(min_px, min(dist_px, max_px))
        percent = (clamped - min_px) / (max_px - min_px)
        return float(percent)
