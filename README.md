# 🖐️ Hand Gesture Volume & Mouse Controller

Control your Windows system volume and mouse cursor in real-time using nothing but your hand and a webcam.

---

## ✨ Features

| Feature | Detail |
|---|---|
| **Dual Modes** | Toggle between **Volume Mode** and **Cursor Mode** with `C` |
| **Volume Control** | Move thumb ↔ index finger apart/together to set volume |
| **Mouse Control** | Point with index finger to move cursor, pinch to left-click |
| **Fist to Mute** | Close your hand to toggle mute (Volume mode) |
| **Smooth animation** | Gestures are interpolated for a natural, jitter-free feel |
| **HUD overlay** | Live gradient volume bar, mode badges, cursor visuals, FPS |
| **Keyboard shortcuts** | `C` to toggle mode, `M` to mute, `Q` / `Esc` to quit |

---

## 🚀 Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

*(Note: Requires Windows, as it uses the `pycaw` API for system audio. We also use `mediapipe` for hand tracking, `opencv-python` for the UI, and `pyautogui` for mouse control).*

### 2. Run the application

```bash
python main.py
```

A window will open showing your webcam feed with the HUD overlay.

---

## 🤌 Gesture Reference

### Volume Mode (Default)
| Gesture | Action |
|---|---|
| Pinch narrow (thumb & index close) | Volume → 0% |
| Spread wide (thumb & index far) | Volume → 100% |
| Smooth pinch/spread | Continuously adjusts volume |
| Fist (all fingers folded) | Toggle mute / unmute |

### Cursor Mode (Press `C` to toggle)
| Gesture | Action |
|---|---|
| Point Index Finger Up | Move the mouse cursor smoothly |
| Double Air Tap (rapidly bend index twice) | Local Left-click |
| Pinch (Thumb & Index close) | Fallback Left-click |

### Keyboard Shortcuts
| Key | Action |
|---|---|
| `C` / `V` | Toggle between Cursor and Volume modes |
| `M` | Toggle mute |
| `Q` / `Esc` | Quit the application |

---

## ⚙️ Configuration

Edit the constants at the top of `main.py` to tune the app:

| Constant | Default | Description |
|---|---|---|
| `CAMERA_INDEX` | `0` | Camera device index |
| `PINCH_MIN_PX` | `25` | Pixel distance = 0% volume |
| `PINCH_MAX_PX` | `230` | Pixel distance = 100% volume |
| `VOLUME_SMOOTHING` | `0.12` | Response smoothing (0=instant, 1=frozen) |
| `MUTE_DEBOUNCE_S` | `1.2` | Seconds between mute toggle actions |
| `MODE_DEBOUNCE_S` | `0.6` | Seconds between mode toggling |

---

## 📁 File Structure

```
volume/
├── main.py              # Entry point & main loop, key handling
├── hand_tracker.py      # MediaPipe Tasks API hand tracking + gesture logic
├── mouse_controller.py  # Mouse movement (pyautogui) & smoothing
├── volume_controller.py # Windows Core Audio API (pycaw)
├── ui_renderer.py       # OpenCV HUD overlay renderer (dual mode)
├── hand_landmarker.task # Local ML model for MediaPipe
├── requirements.txt     # Python dependencies
└── README.md            # This file
```

---

## 🛠️ Requirements

- **Python** 3.9+
- **Windows** (pycaw is Windows-only)
- **Webcam**
- Good lighting for reliable hand detection
