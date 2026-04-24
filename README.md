<h1 align="center">🖐️ Hand Gesture Volume & Mouse Controller</h1>

<p align="center">
  <a href="https://github.com/aloyzero/hand-gestures-/stargazers"><img src="https://img.shields.io/github/stars/aloyzero/hand-gestures-?style=for-the-badge&color=fbbc05" alt="Stars"></a>
  <a href="https://github.com/aloyzero/hand-gestures-/network/members"><img src="https://img.shields.io/github/forks/aloyzero/hand-gestures-?style=for-the-badge&color=ea4335" alt="Forks"></a>
  <a href="https://github.com/aloyzero/hand-gestures-/blob/main/LICENSE"><img src="https://img.shields.io/github/license/aloyzero/hand-gestures-?style=for-the-badge&color=8e44ad" alt="License"></a>
</p>

<p align="center">
  <strong>An intuitive, AI-powered system to control Windows volume and mouse navigation using real-time computer vision.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/OS-Windows-0078d7?style=for-the-badge&logo=windows&logoColor=white" />
  <img src="https://img.shields.io/badge/Python-3.9+-3776ab?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/MediaPipe-00a8cc?style=for-the-badge&logo=google&logoColor=white" />
  <img src="https://img.shields.io/badge/OpenCV-5c3ee8?style=for-the-badge&logo=opencv&logoColor=white" />
</p>

---

## 📖 Overview

This project transforms a standard webcam into a sophisticated input device. By leveraging **Google's MediaPipe** for hand landmark detection and the **Windows Core Audio API**, it allows users to bridge the gap between physical gestures and digital actions. Whether you're presenting, watching media, or improving accessibility, this tool provides a touchless interface for system control.

### 📦 Key Features
- **Hybrid Control:** Toggle between specialized Volume and Cursor modes.
- **Adaptive HUD:** Real-time visual feedback with gradient volume bars and mode indicators.
- **Smoothing Algorithms:** Uses linear interpolation to eliminate cursor jitter for professional-grade precision.
- **Natural Interaction:** Supports intuitive gestures like pinching for volume and pointing for navigation.

---

## 🤌 Gesture Reference

### 🔊 Volume Mode
| Action | Gesture |
| :--- | :--- |
| **Adjust Volume** | Pinch/Spread (Thumb & Index) |
| **Mute/Unmute** | Full Fist |
| **Switch Mode** | Press `C` on Keyboard |

### 🖱️ Cursor Mode
| Action | Gesture |
| :--- | :--- |
| **Move Mouse** | Point Index Finger |
| **Left Click** | Double Air-Tap (Bend Index) |
| **Alternative Click** | Thumb & Index Pinch |

---

## 🚀 Installation & Setup

### Prerequisites
- **Operating System:** Windows 10 or 11
- **Hardware:** Integrated or USB Webcam
- **Environment:** Python 3.9 or higher

### Step-by-Step Installation
1. **Clone the Repository:**
   ```bash
   git clone [https://github.com/aloyzero/hand-gestures-.git](https://github.com/aloyzero/hand-gestures-.git)
   cd hand-gestures-
