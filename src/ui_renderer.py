"""
ui_renderer.py
--------------
Draws a sleek, modern HUD overlay on the webcam feed using OpenCV.
Features interactive bounding box, floating toasts, and circular progress meters.
"""

import cv2
import numpy as np
import time
import math

# ── Palette ─────────────────────────────────────────────────────────────────
PANEL_BG = (20, 20, 20)
TEXT_MAIN = (240, 240, 240)
TEXT_DIM = (160, 160, 160)
ACCENT_VOL = (180, 90, 240)
ACCENT_CURSOR = (255, 120, 0)
ACCENT_MUTE = (40, 40, 240)
ACCENT_CLICK = (0, 255, 255)
GREEN = (120, 240, 120)
WHITE = (255, 255, 255)

# Vue Palette Config
COLOR_RESUMED = (58, 194, 103)  # #67C23A -> BGR
COLOR_PAUSED = (108, 108, 245)  # #F56C6C -> BGR


def _alpha_rect(frame, x, y, w, h, color, alpha=0.6, radius=10):
    overlay = frame.copy()
    if radius <= 0:
        cv2.rectangle(overlay, (x, y), (x + w, y + h), color, -1)
    else:
        cv2.rectangle(overlay, (x + radius, y), (x + w - radius, y + h), color, -1)
        cv2.rectangle(overlay, (x, y + radius), (x + w, y + h - radius), color, -1)
        cv2.circle(overlay, (x + radius, y + radius), radius, color, -1)
        cv2.circle(overlay, (x + w - radius, y + radius), radius, color, -1)
        cv2.circle(overlay, (x + radius, y + h - radius), radius, color, -1)
        cv2.circle(overlay, (x + w - radius, y + h - radius), radius, color, -1)
    cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)


class UIRenderer:
    def __init__(self):
        self._disp_vol = 0.5
        self._click_flash = 0

        # Toast Notification System
        self._notification_text = ""
        self._notification_expire = 0.0

    def show_notification(self, text: str, duration_s: float = 1.0):
        self._notification_text = text
        self._notification_expire = time.time() + duration_s

    def render(
        self,
        frame,
        volume,
        is_muted,
        thumb_pt=None,
        index_pt=None,
        mid_pt=None,
        distance_px=0,
        gesture_label="",
        mode="VOLUME",
        cursor_screen_pos=None,
        clicked=False,
        filter_name="Normal",
        bbox=None,
        active_handle=None,
        circle_progress=0.0,
        flag_detecting=True,
    ) -> np.ndarray:
        """
        Draw the complete HUD onto *frame* in-place.
        """
        h, w = frame.shape[:2]

        if clicked:
            self._click_flash = 8

        # 1. Flip horizontally for mirror effect (so moving right moves cursor right)
        frame = cv2.flip(frame, 1)

        # ── INTERACTIVE BOUNDARY BOX ──────────────────────────────────────────
        if mode == "CURSOR" and bbox is not None and flag_detecting:
            bx, by, bw, bh = bbox
            cv2.rectangle(frame, (bx, by), (bx + bw, by + bh), (255, 0, 255), 2)

            handle_half = 9
            corners = [
                ("tl", (bx, by)),
                ("tr", (bx + bw, by)),
                ("bl", (bx, by + bh)),
                ("br", (bx + bw, by + bh)),
            ]
            for name, (cx, cy) in corners:
                color = (0, 255, 255) if name == active_handle else (255, 0, 255)
                cv2.rectangle(
                    frame,
                    (cx - handle_half, cy - handle_half),
                    (cx + handle_half, cy + handle_half),
                    color,
                    -1,
                )
                cv2.circle(frame, (cx, cy), 3, (0, 0, 0), -1)

        # ── TOP INFO HUD ────────────────────────────────────────────────────
        margin = 20
        panel_w = 320
        panel_h = 100
        _alpha_rect(
            frame, margin, margin, panel_w, panel_h, PANEL_BG, alpha=0.75, radius=12
        )

        info_x = margin + 20

        if not flag_detecting:
            mode_label = "DETECTION PAUSED"
            accent = COLOR_PAUSED
        else:
            mode_label = "VOLUME MODE" if mode == "VOLUME" else "CURSOR MODE"
            accent = ACCENT_VOL if mode == "VOLUME" else ACCENT_CURSOR

        cv2.putText(
            frame,
            mode_label,
            (info_x, 50),
            cv2.FONT_HERSHEY_DUPLEX,
            0.6,
            accent,
            1,
            cv2.LINE_AA,
        )

        if not flag_detecting:
            cv2.putText(
                frame,
                "Hold OPEN HAND to resume tracking",
                (info_x, 75),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.45,
                TEXT_DIM,
                1,
                cv2.LINE_AA,
            )
        else:
            # Status and Filter Name
            if mode == "CURSOR":
                if cursor_screen_pos:
                    sx, sy = cursor_screen_pos
                    status = f"Screen: ({sx}, {sy})"
                else:
                    status = "Point index finger"
                cv2.putText(
                    frame,
                    status,
                    (info_x, 75),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.45,
                    TEXT_DIM,
                    1,
                    cv2.LINE_AA,
                )

                click_col = ACCENT_CLICK if self._click_flash > 0 else TEXT_DIM
                cv2.putText(
                    frame,
                    "Pinch to click",
                    (info_x, 95),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.45,
                    click_col,
                    1,
                    cv2.LINE_AA,
                )
            else:
                mute_text = "  MUTED  " if is_muted else "  LIVE  "
                mute_col = ACCENT_MUTE if is_muted else GREEN
                cv2.putText(
                    frame,
                    mute_text,
                    (info_x, 75),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    mute_col,
                    1,
                    cv2.LINE_AA,
                )

            # Active Filter
            filter_text = f"Filter: {filter_name}"
            cv2.putText(
                frame,
                filter_text,
                (info_x + 130, 75),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                TEXT_DIM,
                1,
                cv2.LINE_AA,
            )

            # Gesture label
            cv2.putText(
                frame,
                gesture_label,
                (info_x, 105),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.42,
                TEXT_DIM,
                1,
                cv2.LINE_AA,
            )

        # ── BOTTOM HINTS ────────────────────────────────────────────────────
        if flag_detecting:
            hint_y = h - 38
            _alpha_rect(frame, 0, hint_y - 4, w, h, PANEL_BG, alpha=0.55, radius=0)
            hints = "[Q] Quit  |  [M] Mute  |  [C] Mode  |  [F] Filter  |  ✋ Hold 5 fingers to pause"
            cv2.putText(
                frame,
                hints,
                (14, h - 14),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.42,
                TEXT_DIM,
                1,
                cv2.LINE_AA,
            )

        # ── CIRCULAR PROGRESS METER ─────────────────────────────────────────
        if circle_progress > 0:
            cx, cy = w // 2, h // 2
            radius = 60
            thickness = 8

            progress_color = COLOR_PAUSED if flag_detecting else COLOR_RESUMED
            center_text = "Pausing..." if flag_detecting else "Resuming..."

            # Background track
            cv2.circle(frame, (cx, cy), radius, (50, 50, 50), thickness, cv2.LINE_AA)

            # Filled arc
            end_angle = int(360 * circle_progress)
            if end_angle > 0:
                cv2.ellipse(
                    frame,
                    (cx, cy),
                    (radius, radius),
                    -90,
                    0,
                    end_angle,
                    progress_color,
                    thickness,
                    cv2.LINE_AA,
                )

            # Center text
            pct_text = f"{int(circle_progress * 100)}%"
            tsz, _ = cv2.getTextSize(pct_text, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)
            cv2.putText(
                frame,
                pct_text,
                (cx - tsz[0] // 2, cy + tsz[1] // 2 - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                TEXT_MAIN,
                2,
                cv2.LINE_AA,
            )

            tsz2, _ = cv2.getTextSize(center_text, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            cv2.putText(
                frame,
                center_text,
                (cx - tsz2[0] // 2, cy + 25),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                progress_color,
                1,
                cv2.LINE_AA,
            )

        # ── FLOATING TOAST NOTIFICATION ─────────────────────────────────────
        if time.time() < self._notification_expire:
            toast_text = self._notification_text
            tsz, _ = cv2.getTextSize(toast_text, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)

            toast_w = tsz[0] + 40
            toast_h = 40
            toast_x = (w - toast_w) // 2
            toast_y = 60 if circle_progress > 0 else (h // 2 - toast_h // 2)

            _alpha_rect(
                frame, toast_x, toast_y, toast_w, toast_h, PANEL_BG, alpha=0.8, radius=8
            )
            cv2.putText(
                frame,
                toast_text,
                (toast_x + 20, toast_y + 26),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                WHITE,
                2,
                cv2.LINE_AA,
            )

        # ── VOLUME BAR RENDERING ────────────────────────────────────────────
        if mode == "VOLUME" and not is_muted and flag_detecting:
            smooth_speed = 0.2
            self._disp_vol += (volume - self._disp_vol) * smooth_speed

            bar_x = w - 60
            bar_y = margin
            bar_w = 24
            bar_h = panel_h

            cv2.rectangle(
                frame, (bar_x, bar_y), (bar_x + bar_w, bar_y + bar_h), (50, 50, 50), -1
            )

            fill_h = int(self._disp_vol * bar_h)
            fill_y = bar_y + bar_h - fill_h
            if fill_h > 0:
                cv2.rectangle(
                    frame,
                    (bar_x, fill_y),
                    (bar_x + bar_w, fill_y + fill_h),
                    ACCENT_VOL,
                    -1,
                )

            vol_str = f"{int(self._disp_vol * 100)}%"
            v_sz, _ = cv2.getTextSize(vol_str, cv2.FONT_HERSHEY_SIMPLEX, 0.4, 1)
            cv2.putText(
                frame,
                vol_str,
                (bar_x + (bar_w - v_sz[0]) // 2, bar_y + bar_h + 18),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.35,
                TEXT_MAIN,
                1,
                cv2.LINE_AA,
            )

        # ── HAND / GESTURE VISUALISATION ────────────────────────────────────
        if flag_detecting:
            if index_pt:
                ix, iy = index_pt[0], index_pt[1]
                cv2.circle(frame, (ix, iy), 8, accent, -1, cv2.LINE_AA)
                cv2.circle(frame, (ix, iy), 4, WHITE, -1, cv2.LINE_AA)

                if thumb_pt and distance_px < 90:
                    tx, ty = thumb_pt[0], thumb_pt[1]
                    click_col = ACCENT_CLICK if distance_px < 48 else accent
                    cv2.line(frame, (ix, iy), (tx, ty), click_col, 2, cv2.LINE_AA)
                    cv2.circle(frame, (tx, ty), 10, click_col, -1, cv2.LINE_AA)
                    cv2.circle(frame, (tx, ty), 5, WHITE, -1, cv2.LINE_AA)

                    mid_x, mid_y = (ix + tx) // 2, (iy + ty) // 2
                    cv2.putText(
                        frame,
                        f"{int(distance_px)}",
                        (mid_x + 10, mid_y),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.4,
                        click_col,
                        1,
                        cv2.LINE_AA,
                    )

            if self._click_flash > 0:
                self._click_flash -= 1
                if index_pt:
                    ix, iy = index_pt[0], index_pt[1]
                    cv2.circle(
                        frame,
                        (ix, iy),
                        index_pt[1] % 20 + 20,
                        ACCENT_CLICK,
                        2,
                        cv2.LINE_AA,
                    )

        return frame
