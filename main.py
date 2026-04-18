"""
main.py
-------
Entry point for the Hand Gesture Control application.
Wraps all controller subsystems and the main tracking loop into a clean Class.
"""

import cv2
import time
import pyautogui
import numpy as np

# Module imports
from src.hand_tracker import HandTracker
from src.volume_controller import VolumeController
from src.mouse_controller import MouseController
from src.ui_renderer import UIRenderer
from src.camera_filters import FilterManager

# ── Configuration ─────────────────────────────────────────────────────────────
CAMERA_INDEX = 0
PINCH_MIN_PX = 25
PINCH_MAX_PX = 230
VOLUME_SMOOTHING = 0.25
MUTE_DEBOUNCE_S = 1.2
MODE_DEBOUNCE_S = 0.6
WINDOW_TITLE = "Hand Gesture Control"


class GestureApp:
    def __init__(self):
        # ── Global State variables ──
        self.mode = "VOLUME"
        self.last_mode_time = 0
        self.last_mute_time = 0

        # Pause logic
        self.flag_detecting = True
        self.pause_start_time = 0.0
        self.circle_progress = 0.0
        self.open_hand_triggered = False

        # Current frame attributes
        self.current_volume = 0.0
        self.gesture_state = "OTHER"
        self.gesture_label = "No hand detected"
        self.cursor_pos = None
        self.dist_px = None
        self.clicked = False

        # UI Boundry Box
        self.bbox = [150, 100, 340, 280]  # [x, y, w, h] defaults
        self.dragging_corner = None
        self.drag_offset_x = 0
        self.drag_offset_y = 0

        print("[INFO] Initializing subsystems...")
        self.tracker = HandTracker(
            max_hands=1, detection_confidence=0.75, tracking_confidence=0.75
        )
        self.mouse_ctrl = MouseController(smoothing=0.35, click_threshold_px=48)
        self.renderer = UIRenderer()
        self.filter_mgr = FilterManager()
        self.vol_ctrl = VolumeController()

        cv2.namedWindow(WINDOW_TITLE)
        # Bind the mouse callback explicitly via a bound method proxy
        cv2.setMouseCallback(WINDOW_TITLE, self._mouse_event_handler)

        self.current_volume = self.vol_ctrl.get_volume_percent()

    def _mouse_event_handler(self, event, x, y, flags, param):
        """Processes OpenCV mouse clicks for resizing the boundry box."""
        bx, by, bw, bh = self.bbox
        handle_size = 15

        corners = {
            "tl": (bx, by),
            "tr": (bx + bw, by),
            "bl": (bx, by + bh),
            "br": (bx + bw, by + bh),
        }

        if event == cv2.EVENT_LBUTTONDOWN:
            for name, (cx, cy) in corners.items():
                if abs(x - cx) <= handle_size and abs(y - cy) <= handle_size:
                    self.dragging_corner = name
                    self.drag_offset_x = x - cx
                    self.drag_offset_y = y - cy
                    return

        elif event == cv2.EVENT_MOUSEMOVE:
            if self.dragging_corner:
                new_x = x - self.drag_offset_x
                new_y = y - self.drag_offset_y

                if self.dragging_corner == "tl":
                    bw += bx - new_x
                    bh += by - new_y
                    bx, by = new_x, new_y
                elif self.dragging_corner == "tr":
                    bw = new_x - bx
                    bh += by - new_y
                    by = new_y
                elif self.dragging_corner == "bl":
                    bw += bx - new_x
                    bh = new_y - by
                    bx = new_x
                elif self.dragging_corner == "br":
                    bw = new_x - bx
                    bh = new_y - by

                bw = max(40, min(bw, 640 - bx))
                bh = max(40, min(bh, 480 - by))
                bx = max(0, min(bx, 640 - 40))
                by = max(0, min(by, 480 - 40))

                self.bbox = [int(bx), int(by), int(bw), int(bh)]

        elif event == cv2.EVENT_LBUTTONUP:
            self.dragging_corner = None

    def _process_pause_logic(self, now: float):
        """Processes the OPEN_HAND hold timer for pausing/resuming."""
        if self.gesture_state == "OPEN_HAND":
            if self.pause_start_time == 0:
                self.pause_start_time = now
            else:
                elapsed = now - self.pause_start_time
                self.circle_progress = min(1.0, elapsed / 0.8)

                if self.circle_progress >= 1.0 and not self.open_hand_triggered:
                    self.flag_detecting = not self.flag_detecting
                    text = (
                        "Detection Paused"
                        if not self.flag_detecting
                        else "Detection Resumed"
                    )
                    self.renderer.show_notification(text, 1.8)
                    self.open_hand_triggered = True
        else:
            self.pause_start_time = 0.0
            self.circle_progress -= 0.1
            if self.circle_progress < 0:
                self.circle_progress = 0.0
            self.open_hand_triggered = False

    def _process_volume_mode(
        self, now: float, thumb_pt: tuple, index_pt: tuple, in_bounds: bool
    ) -> tuple:
        """Processes Volume mode interactions returning updated thumb coordinates."""
        if self.gesture_state == "FIST":
            if now - self.last_mute_time > MUTE_DEBOUNCE_S:
                self.vol_ctrl.toggle_mute()
                self.renderer.show_notification(
                    "MUTED" if self.vol_ctrl.is_muted() else "UNMUTED", 1.0
                )
                self.last_mute_time = now

        if self.dist_px is not None and self.gesture_state == "INDEX_UP":
            target_volume = self.tracker.map_distance_to_volume(
                self.dist_px, PINCH_MIN_PX, PINCH_MAX_PX
            )
            self.current_volume += (
                target_volume - self.current_volume
            ) * VOLUME_SMOOTHING
            if not self.vol_ctrl.is_muted():
                self.vol_ctrl.set_volume_percent(self.current_volume)

        if self.vol_ctrl.is_muted():
            self.gesture_label = "🔊  Volume is Muted (Make a fist to toggle)"
        elif self.gesture_state == "INDEX_UP":
            self.gesture_label = f"🤌  Volume Tracking: {int(self.dist_px)} px"
        else:
            self.gesture_label = "☝️  Raise index and pinch thumb to set volume"

        if self.gesture_state != "INDEX_UP":
            return None  # hide thumb point rendering
        return thumb_pt

    def _process_cursor_mode(self, w: int, h: int, index_pt: tuple) -> None:
        """Processes Cursor mode interactions."""
        if self.gesture_state == "INDEX_UP" and index_pt is not None:
            self.cursor_pos = self.mouse_ctrl.move(index_pt, w, h, self.bbox)
        else:
            self.cursor_pos = None

        is_pointing = self.gesture_state == "INDEX_UP"
        is_bent = self.gesture_state == "FIST"

        if self.mouse_ctrl.try_double_tap(is_pointing, is_bent):
            self.clicked = True
        elif self.dist_px is not None and is_pointing:
            if self.mouse_ctrl.try_click(self.dist_px):
                self.clicked = True

        self.current_volume = self.vol_ctrl.get_volume_percent()

        if self.mouse_ctrl._tap_state > 0:
            self.gesture_label = f"☝️  Air Tapping... ({self.mouse_ctrl._tap_state}/3)"
        elif not is_pointing:
            self.gesture_label = "☝️  Raise index finger to control cursor"
        elif self.dist_px < 48:
            self.gesture_label = "🤏  Pinch  →  Click!"
        else:
            self.gesture_label = "☝️  Pointing  →  Moving cursor"

    def run(self):
        """Main camera execution loop."""
        cap = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_DSHOW)
        if not cap.isOpened():
            print("[ERROR] Cannot open camera.")
            return

        print("[INFO] Starting tracking loop. Press Q to exit.")
        self.renderer.show_notification("App Started!", 2.0)

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            h, w = frame.shape[:2]
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            timestamp = int(time.time() * 1000)
            results = self.tracker.process_frame(frame_rgb, timestamp)

            # Reset Loop Globals
            now = time.time()
            thumb_pt, index_pt, mid_pt = None, None, None
            self.dist_px = None
            self.clicked = False
            self.gesture_state = "OTHER"
            self.gesture_label = "No hand detected"
            self.cursor_pos = None

            if results and results.hand_landmarks:
                landmarks = results.hand_landmarks[0]
                handedness = results.handedness[0][0].category_name

                self.gesture_state = self.tracker.get_gesture_state(
                    landmarks, handedness
                )
                in_bounds = self.tracker.is_hand_in_boundary(landmarks, w, h, self.bbox)

                self._process_pause_logic(now)

                if self.flag_detecting and (in_bounds or self.mode == "VOLUME"):
                    index_pt = self.tracker.get_index_finger_point(landmarks, w, h)
                    thumb_pt = self.tracker.get_thumb_finger_point(landmarks, w, h)

                    self.dist_px = self.tracker.get_pinch_distance(thumb_pt, index_pt)
                    mid_pt = (
                        (index_pt[0] + thumb_pt[0]) // 2,
                        (index_pt[1] + thumb_pt[1]) // 2,
                    )

                    if self.mode == "VOLUME":
                        thumb_pt = self._process_volume_mode(
                            now, thumb_pt, index_pt, in_bounds
                        )
                    else:
                        self._process_cursor_mode(w, h, index_pt)

                elif not in_bounds and self.flag_detecting:
                    self.gesture_label = "✋ Hand out of tracking boundary!"
                elif not self.flag_detecting:
                    self.gesture_label = "⏸️ Detection paused."

            # Visual Rendering Pipeline
            frame = self.filter_mgr.apply(frame)
            frame = self.renderer.render(
                frame,
                volume=self.current_volume,
                is_muted=self.vol_ctrl.is_muted(),
                thumb_pt=thumb_pt,
                index_pt=index_pt,
                mid_pt=mid_pt,
                distance_px=self.dist_px or 0,
                gesture_label=self.gesture_label,
                mode=self.mode,
                cursor_screen_pos=self.cursor_pos,
                clicked=self.clicked,
                filter_name=self.filter_mgr.get_current_name(),
                bbox=self.bbox,
                active_handle=self.dragging_corner,
                circle_progress=self.circle_progress,
                flag_detecting=self.flag_detecting,
            )

            cv2.imshow(WINDOW_TITLE, frame)

            # Key Handling
            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), ord("Q"), 27):
                break

            now = time.time()
            if key in (ord("c"), ord("C"), ord("v"), ord("V")):
                if now - self.last_mode_time > MODE_DEBOUNCE_S:
                    if self.mode == "VOLUME":
                        self.mode = "CURSOR"
                        self.mouse_ctrl.reset_smooth()
                        self.renderer.show_notification("Switched to CURSOR Mode", 1.5)
                    else:
                        self.mode = "VOLUME"
                        self.renderer.show_notification("Switched to VOLUME Mode", 1.5)
                    self.last_mode_time = now

            if key in (ord("f"), ord("F")):
                self.filter_mgr.cycle_next()
                self.renderer.show_notification(
                    f"Filter: {self.filter_mgr.get_current_name()}", 1.5
                )

        self.cleanup()

    def cleanup(self):
        self.tracker.close()
        cv2.destroyAllWindows()
        print("[INFO] Application gracefully terminated.")


if __name__ == "__main__":
    app = GestureApp()
    app.run()
