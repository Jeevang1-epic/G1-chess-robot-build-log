import json
import re

import numpy as np

from scene import ARMS, CFG, SITE
from chess_robot_hardware.board_profile import SQUARE_MM
from chess_robot_hardware.robot_game import SLOT_CLEAR_OF_MARKER_MM, SLOTS

# per-arm reach at pick height from docs/ROSCON_SETUP_REPORT_2026-11-29.md (COM5 also in the calibration's reach_check)
EXTRA = {"right": ["d5", "e5"], "left": ["c4", "d4", "e4"]}
RANKS = {"right": "1234", "left": "5678"}
CORNER = {"40": "by h8", "41": "by a8", "42": "by a1", "43": "by h1"}
NAME = {"right": "COM6", "left": "COM5"}


def reach(side):
    return sorted({f + r for f in "abcdefgh" for r in RANKS[side]} | set(EXTRA[side]))


def missed_note(why):
    if why.startswith("flange radius"):
        return f"not reached, {why} (limit {CFG['limits']['max_flange_radius_mm']:.0f} mm)"
    return f"not reached, {why.replace(' deg', '°')} (limit {CFG['limits']['max_j2_deg_at_pick']:.0f}°)"


def slots():
    marks = {k: np.asarray(v, float) for k, v in CFG["board_anchors_mm"].items()}
    out = []
    for side in ("right", "left"):
        for xy in SLOTS[side]:
            tag, gap = min(((k, float(np.hypot(*(np.asarray(xy) - m)))) for k, m in marks.items()), key=lambda t: t[1])
            ok = ARMS[side].reachable(*xy)[0]
            if not ok:
                note = f"left out: outside {NAME[side]}'s reach with the committed calibration"
            elif gap < SLOT_CLEAR_OF_MARKER_MM:
                note = f"left out: {gap:.1f} mm from tag {tag}, under the {SLOT_CLEAR_OF_MARKER_MM:.0f} mm clearance"
            else:
                note = f"in use: reachable, {gap:.1f} mm from the nearest tag"
            out.append({"arm": NAME[side], "xy": list(xy), "used": bool(ok and gap >= SLOT_CLEAR_OF_MARKER_MM), "note": note})
    return out


def plan():
    arms = CFG["arms"]
    return {
        "square_mm": SQUARE_MM,
        "frame_mm": 290,
        "base_diameter_mm": 158,
        "arms": {
            "com6": {"name": "COM6", "role": "plays White", "axis": [round(v, 2) for v in arms["right"]["axis"]],
                     "yaw": f"{arms['right']['yaw']:.2f}", "edge_mm": 162},
            "com5": {"name": "COM5", "role": "Black side, helper", "axis": [round(v, 2) for v in arms["left"]["axis"]],
                     "yaw": f"{arms['left']['yaw']:.2f}".replace("-", "−"), "edge_mm": 159},
        },
        "reach": {"com6": reach("right"), "com5": reach("left")},
        "labels": {"com6": "COM6 only", "com5": "COM5 only", "both": "both arms, a hand-over square"},
        "com5_missed": {sq: missed_note(why) for sq, why in CFG["reach_check"]["missed"].items()},
        "tags": [{"id": int(k), "xy": [round(v, 2) for v in xy], "corner": CORNER[k]}
                 for k, xy in sorted(CFG["board_anchors_mm"].items())],
        "slots": slots(),
        "camera": "camera on a pole, about 61 cm to this side, 1.28 m up, tilted about 27°",
    }


def main():
    assert CFG["reach_check"]["arm"] == "COM5" and set(CFG["reach_check"]["missed"]) == set(
        f + r for f in "abcdefgh" for r in "12345678") - set(reach("left"))
    page = SITE / "index.html"
    html = page.read_text(encoding="utf-8")
    blob = json.dumps(plan(), ensure_ascii=False, separators=(",", ":"))
    html, n = re.subn(r'(<script type="application/json" id="plan-data">).*?(</script>)',
                      lambda m: m.group(1) + blob + m.group(2), html, flags=re.S)
    assert n == 1
    page.write_text(html, encoding="utf-8")
    print(f"plan data: {len(blob)} bytes")


if __name__ == "__main__":
    main()
