import json
import math
import sys
from pathlib import Path

import numpy as np

SITE = Path(__file__).resolve().parents[1]
REPO = SITE.parent
sys.path[:0] = [str(REPO / "software/chess_robot"), str(REPO / "ros2_ws/src/chess_robot_core")]

import chess  # noqa: E402
from chess_robot_hardware import robot_game as rg  # noqa: E402
from chess_robot_hardware.board_profile import SQUARE_MM  # noqa: E402
from chess_robot_hardware.robot_demo import Arm  # noqa: E402

CFG = json.loads((REPO / "software/chess_robot/config/robot_demo_calibration.json").read_text())
ARMS = {side: Arm(side, CFG["arms"][side], CFG) for side in ("right", "left")}
for a in ARMS.values():
    a.home = {"x_mm": 60.0, "y_mm": 0.0, "z_mm": -20.0}
NAME = {"right": "COM6", "left": "COM5"}
RELAY = ["c4", "d4", "e4", "d5", "e5"]
HALF = 4 * SQUARE_MM
CUP_ABOVE_BOARD_MM = CFG["cup_height_offset_mm"]
REAR_MM, FORE_MM = 135.0, 147.0

SCALE = 1.6
XR, YR = 235.0, 395.0
W, H = int(2 * YR * SCALE), int(2 * XR * SCALE)
A = np.array([[0.0, SCALE, YR * SCALE], [-SCALE, 0.0, XR * SCALE], [0.0, 0.0, 1.0]])


def to_px(x, y, k=1.0):
    p = A @ np.array([x, y, 1.0])
    return float(p[0] * k), float(p[1] * k)


def square_xy(name):
    sq = chess.parse_square(name)
    return (-3.5 * SQUARE_MM + chess.square_file(sq) * SQUARE_MM, -3.5 * SQUARE_MM + chess.square_rank(sq) * SQUARE_MM)


def pick_z_for(top_mm):
    return float(CFG["pick_z_mm"]) + float(top_mm) - float(CFG["cube_top_mm"]) + rg.board_raise_mm(CFG)


def reach_extra_depth(flange_r, pawn=False):
    rd = CFG["reach_depth"]
    ref = float(rd["ref_r_mm"]["pawn" if pawn else "other"])
    return min(float(rd["max_mm"]), max(0.0, float(rd["mm_per_mm"]) * (flange_r - ref)))


def travel_z(piece_top):
    tops = CFG["piece_top_mm"]
    tallest = max(v for k, v in tops.items() if not k.startswith("_"))
    return max(float(ARMS["left"].c["transit_z_mm"]), tallest + float(CFG["piece_clearance_mm"]) + pick_z_for(piece_top))


def joints(side, flange_xyz):
    return ARMS[side].kin.ik_mm(float(flange_xyz[0]), float(flange_xyz[1]), float(flange_xyz[2]), 0.0)


def chain_board(side, flange_xyz):
    """Top-down points (board mm) of base axis, elbow, flange and cup, plus joint angles."""
    arm = ARMS[side]
    j1, j2, j3, _ = joints(side, flange_xyz)
    a = math.radians(j1 + arm.c["yaw"])
    u = np.array([math.cos(a), math.sin(a)])
    axis = np.array(arm.c["axis"], float)
    rf = math.hypot(flange_xyz[0], flange_xyz[1])
    elbow_r = REAR_MM * math.sin(math.radians(j2))
    return {"axis": axis, "elbow": axis + u * elbow_r, "flange": axis + u * rf, "cup": axis + u * (rf + arm.tool),
            "u": u, "j": (j1, j2, j3), "rf": rf, "z": float(flange_xyz[2])}
