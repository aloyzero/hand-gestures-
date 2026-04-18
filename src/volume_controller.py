"""
volume_controller.py
--------------------
Windows system volume control using the pycaw library (Core Audio API).
Compatible with pycaw >= 20251023 which returns an AudioDevice from GetSpeakers().
"""

import numpy as np
from pycaw.pycaw import AudioUtilities


class VolumeController:
    """Controls the Windows system master volume via pycaw."""

    def __init__(self):
        # Modern pycaw: GetSpeakers() → AudioDevice with .EndpointVolume
        device = AudioUtilities.GetSpeakers()
        self._volume = device.EndpointVolume

        vol_range = self._volume.GetVolumeRange()
        self.min_db: float = vol_range[0]  # e.g. -65.25
        self.max_db: float = vol_range[1]  # e.g.   0.0

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_volume_percent(self) -> float:
        """Return current master volume as a value in [0.0, 1.0]."""
        return self._volume.GetMasterVolumeLevelScalar()

    def set_volume_percent(self, level: float) -> None:
        """
        Set the master volume to *level* (clamped to [0.0, 1.0]).
        Uses the scalar (linear) interface so 0.5 → ~50% perceived loudness.
        """
        level = float(np.clip(level, 0.0, 1.0))
        self._volume.SetMasterVolumeLevelScalar(level, None)

    def is_muted(self) -> bool:
        return bool(self._volume.GetMute())

    def set_mute(self, mute: bool) -> None:
        self._volume.SetMute(int(mute), None)

    def toggle_mute(self) -> bool:
        """Toggle mute state. Returns the new mute state."""
        new_state = not self.is_muted()
        self.set_mute(new_state)
        return new_state
