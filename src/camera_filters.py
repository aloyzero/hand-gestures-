"""
camera_filters.py
-----------------
Image processing filters for the OpenCV webcam frame.
Includes a manager to easily apply and cycle through different styles.
"""

import cv2
import numpy as np


class FilterManager:
    def __init__(self):
        # Define available filters
        self.filters = [
            {"name": "Normal", "func": self._filter_normal},
            {"name": "Sepia", "func": self._filter_sepia},
            {"name": "Grayscale", "func": self._filter_grayscale},
            {"name": "Cyberpunk", "func": self._filter_cyberpunk},
            {"name": "Sketch", "func": self._filter_sketch},
            {"name": "Thermal", "func": self._filter_thermal},
        ]
        self._current_index = 0

    def cycle_next(self):
        """Move to the next filter in the list."""
        self._current_index = (self._current_index + 1) % len(self.filters)

    def get_current_name(self) -> str:
        """Return the display name of the active filter."""
        return self.filters[self._current_index]["name"]

    def apply(self, frame: np.ndarray) -> np.ndarray:
        """Apply the currently selected filter to the frame."""
        func = self.filters[self._current_index]["func"]
        return func(frame)

    # ── Filter Implementations ────────────────────────────────────────────────

    def _filter_normal(self, frame: np.ndarray) -> np.ndarray:
        return frame

    def _filter_sepia(self, frame: np.ndarray) -> np.ndarray:
        # Standard Sepia transformation matrix
        kernel = np.array(
            [[0.272, 0.534, 0.131], [0.349, 0.686, 0.168], [0.393, 0.769, 0.189]]
        )
        sepia = cv2.transform(frame, kernel)
        sepia = np.clip(sepia, 0, 255).astype(np.uint8)
        return sepia

    def _filter_grayscale(self, frame: np.ndarray) -> np.ndarray:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        # Convert back to BGR so we can still draw colored UI on top
        return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)

    def _filter_cyberpunk(self, frame: np.ndarray) -> np.ndarray:
        """High contrast, shifts colors towards neon pinks and cyans."""
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV).astype(np.float32)

        # Shift hue broadly
        hsv[:, :, 0] = (hsv[:, :, 0] + 25) % 180
        # Boost saturation and value
        hsv[:, :, 1] = np.clip(hsv[:, :, 1] * 1.5, 0, 255)
        hsv[:, :, 2] = np.clip(hsv[:, :, 2] * 1.2, 0, 255)

        return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)

    def _filter_sketch(self, frame: np.ndarray) -> np.ndarray:
        """Pencil sketch effect."""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        inv = 255 - gray
        blur = cv2.GaussianBlur(inv, (21, 21), 0)
        sketch = cv2.divide(gray, 255 - blur, scale=256)

        # Merge back to BGR so UI renders in color
        return cv2.cvtColor(sketch, cv2.COLOR_GRAY2BGR)

    def _filter_thermal(self, frame: np.ndarray) -> np.ndarray:
        """Predator heat-vision style."""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        # Apply OpenCV's built-in pseudocolor map
        return cv2.applyColorMap(gray, cv2.COLORMAP_JET)
