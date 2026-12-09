"""The black move seen in the ROSCon clip: COM5 lifts the black piece off f6 and places it inside h8.

Waypoints follow Game.transfer() in robot_game.py. Phase boundaries are hand-marked on the video (+-0.2 s)."""
import math

import numpy as np

from scene import ARMS, CFG, pick_z_for, reach_extra_depth, rg, square_xy, travel_z

SIDE = "left"
SOURCE = "f6"
TARGET = "h8"
TARGET_XY = square_xy(TARGET)
PIECE = "knight"
CLIP = (11.40, 18.90)

arm = ARMS[SIDE]
top = CFG["piece_top_mm"][PIECE]
tz = travel_z(top)
src = arm.b2f(*square_xy(SOURCE))
dst = arm.b2f(*TARGET_XY)
pick = pick_z_for(top) - CFG["pick_deeper_mm"][PIECE] - reach_extra_depth(float(np.linalg.norm(src)))
place = pick_z_for(top) - reach_extra_depth(float(np.linalg.norm(dst)))
home = np.array([arm.home["x_mm"], arm.home["y_mm"]])
lift = home * (rg.Game.LIFT_RADIUS_MM / float(np.linalg.norm(home)))
hz = arm.home["z_mm"]

P = {
    "park": (*home, hz), "lift_lo": (*lift, hz), "lift_hi": (*lift, tz),
    "src_hi": (*src, tz), "src_lo": (*src, pick), "dst_hi": (*dst, tz), "dst_lo": (*dst, place),
}
PHASES = [
    (11.40, 11.70, ["park"], "parked", False, "empty"),
    (11.70, 12.80, ["park", "lift_lo", "lift_hi", "src_hi"], "out to f6 at travel height", False, "empty"),
    (12.80, 13.10, ["src_hi"], "camera look over f6 (0.3 s)", False, "empty"),
    (13.10, 13.40, ["src_hi", "src_lo"], "down to pick height", False, "empty"),
    (13.40, 14.40, ["src_lo"], "suction dwell (1.0 s)", True, "carry"),
    (14.40, 14.80, ["src_lo", "src_hi"], "lift", True, "carry"),
    (14.80, 16.50, ["src_hi", "dst_hi"], "carry f6 -> h8", True, "carry"),
    (16.50, 17.00, ["dst_hi", "dst_lo"], "down to place height", True, "carry"),
    (17.00, 17.50, ["dst_lo"], "release on h8", False, "empty"),
    (17.50, 18.30, ["dst_lo", "dst_hi"], "lift", False, "empty"),
    (18.30, 19.70, ["dst_hi", "lift_hi", "lift_lo", "park"], "back to park", False, "empty"),
]
PROFILE = {"empty": CFG["fast_profile"], "carry": CFG["profile"]}


def min_jerk(s):
    return s * s * s * (10 - 15 * s + 6 * s * s)


def along(points, s):
    pts = [np.array(P[p], float) for p in points]
    if len(pts) == 1:
        return pts[0]
    seg = [np.linalg.norm(b - a) for a, b in zip(pts, pts[1:])]
    d = s * sum(seg)
    for (a, b), L in zip(zip(pts, pts[1:]), seg):
        if d <= L or L == seg[-1]:
            return a + (b - a) * (min(d, L) / L if L else 0.0)
        d -= L
    return pts[-1]


def state(t):
    for t0, t1, pts, label, suction, _ in PHASES:
        if t <= t1:
            s = min_jerk(min(1.0, max(0.0, (t - t0) / (t1 - t0))))
            return {"flange": along(pts, s), "phase": label, "suction": suction,
                    "attached": suction or (label == "release" and t < t0 + 0.05)}
    return {"flange": np.array(P["park"]), "phase": "parked", "suction": False, "attached": False}


def piece_xy(t):
    if t < 13.40:
        return np.array(square_xy(SOURCE)), "board"
    if t < 17.00:
        return None, "cup"
    return np.array(TARGET_XY, float), "board"


def trapezoid(dist, v, a):
    if dist <= v * v / a:
        return 2 * math.sqrt(dist / a)
    return dist / v + v / a


def predicted(phase):
    t0, t1, pts, _, _, prof = phase
    if len(pts) == 1:
        return t1 - t0
    p = PROFILE[prof]
    xs = [np.array(P[k]) for k in pts]
    return sum(trapezoid(float(np.linalg.norm(b - a)), p["coord_speed_mm_s"], p["coord_accel_mm_s2"]) for a, b in zip(xs, xs[1:]))


if __name__ == "__main__":
    print(f"travel z {tz:.1f}  pick z {pick:.1f}  place z {place:.1f}  target {TARGET} {TARGET_XY}")
    for k, v in P.items():
        j = arm.kin.ik_mm(*v, 0.0)
        print(f"{k:8s} flange ({v[0]:7.1f},{v[1]:7.1f},{v[2]:6.1f})  r {math.hypot(v[0], v[1]):5.1f}  J1 {j[0]:6.1f} J2 {j[1]:5.1f} J3 {j[2]:5.1f}")
    for ph in PHASES:
        print(f"{ph[3]:32s} observed {ph[1] - ph[0]:4.2f} s   speed profile {predicted(ph):4.2f} s")
