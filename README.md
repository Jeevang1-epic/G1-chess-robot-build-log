# Two Dobots, One Camera: Chess Robot Build Log

Engineering build log for an end-to-end, camera-only dual-arm chess robot built solo with two opposing 4-DOF Dobot Magicians, a single side-mounted 5 MP Hikrobot camera, untagged flat-top 3D-printed chess pieces, and Stockfish—plus a parallel LeRobot SO-101 arm with computed IK and ACT policy picks.

- **Live Build Log:** https://jeevang1-epic.github.io/G1-chess-robot-build-log/
- **Robot & Perception Code:** https://github.com/Jeevang1-epic/chess-robot-dobot

![Dual-Dobot chess robot rig at ROSCon India 2026](media/photos/roscon-dual-dobot.webp)

## System Summary

| Metric | Value |
| :--- | :--- |
| Hardware | 2 x Dobot Magician (4-DOF, suction end-effectors), Hikrobot MV-CE050-30UC (5 MP) |
| Board | 279 mm playing area (8 x 34.875 mm squares), 4 corner AprilTags (IDs 40–43) |
| Shared Relay Workspace | 5 center squares (`c4`, `d4`, `e4`, `d5`, `e5`) at ~80 mm base spacing |
| Camera-to-Arm Fit RMS | 1.28 mm (COM6) / 1.62 mm (COM5) |
| Square Classifier | ResNet-18 (`empty` / `white` / `black`), 71,296 auto-labelled crops from 54 recordings |
| Held-Out Accuracy | 1 wrong square in 512 unseen squares (down from 9); 67 / 75 moves read at 30% light |
| Fault Recovery | Up to 8 pick retries per move; ~30 s automatic J1 recalibration after mid-game restart |
| Field Deployment | Won full game vs human (Stockfish skill 20); recalibrated on site and played live at ROSCon India 2026 through Day 2 |

## Interactive Sections on the Site

- **Top-down scale workspace plan:** Hover/tab inspection for every square's reachability, base axes, corner tags, and capture slots.
- **Sim-vs-Real wipe & video comparison:** Calibrated COM5 kinematics (`f6 -> h8`) overlaid against the rectified ROSCon phone video.
- **Build Evolution carousel:** 8-step hardware progression from taped paper board to the final untagged dual-arm rig.
- **Occupancy Move Decoder:** Interactive checker showing how 3-class occupancy (`empty` / `white` / `black`) resolves openings, captures, castling, and en passant with identical flat-top pieces.
- **8-try pick retry stepper & failure log:** Step-by-step pick recovery geometry and dated failure measurements.
- **74-second 60 fps overview video:** End-to-end visual summary of calibration, perception, dual-arm sync, Sim-vs-Real, ROSCon Day 2, and SO-101.

## Repository Layout

```text
index.html     Static build log page (no external JS frameworks)
assets/        Self-hosted Newsreader / Inter / JetBrains Mono fonts, CSS, and vanilla JS
media/         Compressed WebP/JPEG photos, posters, and web-optimized MP4/GIF clips
tools/         Python scripts used to generate calibration figures, Sim-vs-Real renders, and data tables
```

## Local Preview

```bash
python -m http.server 8000
```

Then open `http://localhost:8000/`.
