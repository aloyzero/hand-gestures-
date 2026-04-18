"""
mouse_controller.py
-------------------
Smooth mouse movement and click control via pyautogui.
Maps webcam frame coordinates → screen coordinates with
exponential smoothing to eliminate jitter.
"""

import pyautogui
import math
import time

pyautogui.FAILSAFE = True  # move to top-left corner to abort
pyautogui.PAUSE = 0.0  # no delay between calls for max responsiveness


class MouseController:
    """Maps hand landmark positions to mouse cursor movement and clicks."""

    def __init__(self, smoothing: float = 0.18, click_threshold_px: float = 38):
        """
        Args:
            smoothing         : EMA factor [0..1]. Lower = smoother but laggier.
            click_threshold_px: pinch distance (px) below which a click fires.
        """
        self.smoothing = smoothing
        self.click_threshold_px = click_threshold_px

        # Screen size (pixels)
        self.screen_w, self.screen_h = pyautogui.size()

        # Smoothed cursor position (initialise to screen centre)
        self._sx = self.screen_w / 2.0
        self._sy = self.screen_h / 2.0

        # Click state
        self._click_held = False  # prevent repeated clicks on sustained pinch
        self._click_cooldown = 0  # frame countdown after a click

        # Double-Tap state machine
        self._tap_state = 0
        self._last_tap_time = time.time()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def move(self, index_tip, frame_w: int, frame_h: int, bbox: tuple = None) -> tuple:
        """
        Smoothly move the cursor relative to the interactive boundary box.

        Args:
            index_tip   : (x, y) pixel position of the index fingertip
            frame_w/h   : webcam frame dimensions
            bbox        : (left, top, width, height) of the tracking zone
        """
        if bbox:
            bx, by, bw, bh = bbox
        else:
            # Fallback to default inner 15% margin if bbox is none
            mx = int(0.15 * frame_w)
            my = int(0.15 * frame_h)
            bx, by, bw, bh = mx, my, frame_w - 2 * mx, frame_h - 2 * my

        # Map from the active zone to [0, 1]
        nx = (index_tip[0] - bx) / bw
        ny = (index_tip[1] - by) / bh

        # Clamp to [0, 1]
        nx = max(0.0, min(1.0, nx))
        ny = max(0.0, min(1.0, ny))

        # Target screen position
        tx = nx * self.screen_w
        ty = ny * self.screen_h

        # Exponential moving average smoothing
        self._sx += (tx - self._sx) * self.smoothing
        self._sy += (ty - self._sy) * self.smoothing

        pyautogui.moveTo(int(self._sx), int(self._sy))
        return int(self._sx), int(self._sy)

    def try_double_tap(self, is_pointing: bool, is_bent: bool) -> bool:
        """
        Detects an index finger double tap (bend -> point -> bend -> point).
        """
        now = time.time()

        # Reset state machine if took too long (0.6 seconds per transition to be snappy)
        if self._tap_state > 0 and now - self._last_tap_time > 0.6:
            self._tap_state = 0

        # State 0: Wait for first bend
        if self._tap_state == 0:
            if is_bent:
                self._tap_state = 1
                self._last_tap_time = now

        # State 1: Wait for first release (pointing again)
        elif self._tap_state == 1:
            if is_pointing:
                self._tap_state = 2
                self._last_tap_time = now

        # State 2: Wait for second bend
        elif self._tap_state == 2:
            if is_bent:
                self._tap_state = 3
                self._last_tap_time = now

        # State 3: Wait for second release (pointing again) -> CLICK
        elif self._tap_state == 3:
            if is_pointing:
                self._tap_state = 0
                pyautogui.click()
                return True

        return False

    def try_click(self, pinch_distance_px: float) -> bool:
        """
        Fire a left-click when the pinch distance drops below the threshold.
        Debounced: only one click per pinch gesture (must release to re-click).

        Returns:
            True if a click was fired this call.
        """
        if self._click_cooldown > 0:
            self._click_cooldown -= 1
            return False

        if pinch_distance_px < self.click_threshold_px:
            if not self._click_held:
                pyautogui.click()
                self._click_held = True
                self._click_cooldown = 12  # ~0.4 s at 30 fps
                return True
        else:
            self._click_held = False

        return False

    def reset_smooth(self):
        """Re-centre the smoothed position when re-entering cursor mode."""
        self._sx = self.screen_w / 2.0
        self._sy = self.screen_h / 2.0
