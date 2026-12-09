import argparse
import json
import subprocess
from pathlib import Path

from PIL import Image

import cards

SITE = Path(__file__).resolve().parents[1]
REPO = SITE.parent
FOOT = SITE / "footage"
PHOTO = FOOT / "photos"
EV = REPO / "docs/hardware/evidence"
FPS = 30
X264 = ["-c:v", "libx264", "-preset", "slow", "-crf", "19", "-profile:v", "high", "-level", "4.1",
        "-pix_fmt", "yuv420p", "-r", str(FPS), "-video_track_timescale", "15360", "-an"]

SEGMENTS = [
    dict(kind="video", src=FOOT / "roscon_topdown_capture.mp4", ss=11.4, to=18.9, speed=1.5,
         label="ROSCon India 2026 · 1.5x",
         main="The robot captures on f6. First the left arm clears the black piece.",
         sub="Two Dobot Magicians, one camera on a pole, no tags on the pieces. Stockfish plays the robot side at skill 20."),
    dict(kind="title", dur=3.0, kicker="Puttala Jeevan Kumar · November 2026",
         title="Two arms, one camera, a full game of chess",
         lines=["Two Dobot Magicians and camera-only perception, built solo between 10 and 30 Nov 2026."]),
    dict(kind="still", dur=3.0, src=REPO / "docs/milestone2-gazebo.png",
         label="4 Oct – 9 Nov · before the hardware",
         main="146 commits of a Franka FR3 chess world in Gazebo. No real arm yet.",
         sub="On 10 Nov I switched to two Dobot Magicians and started again on real hardware."),
    dict(kind="still", dur=3.5, src=PHOTO / "01_board_and_markers.jpg",
         label="10–12 Nov · days 1–3",
         main="Learning the arm and the camera from scratch.",
         sub="Paper board, four AprilTags (IDs 40–43) at the corners. Camera intrinsics from 29 views: 0.89 px RMS."),
    dict(kind="still", dur=3.5, src=EV / "2026-11-14/screenshot_04_final_verified.png",
         label="14 Nov · day 5",
         main="First tracked move: I moved e2→e4 by hand and the camera measured it.",
         sub="70.49 mm measured against 69.75 mm expected. The arms had not moved yet."),
    dict(kind="still", dur=3.5, src=PHOTO / "04_camera_only_chess_a.jpg",
         label="14 Nov · day 5",
         main="Camera-only chess: 32 tagged cubes, 32 of 32 bound to their squares.",
         sub="Board pose from the four corner tags: 0.48 px reprojection RMS. Stockfish replies on screen."),
    dict(kind="still", dur=4.0, src=EV / "2026-11-15/live_demo/frames/06_layout_after_bases_moved_back.jpg",
         label="15 Nov · day 6 · first motion",
         main="Bug: my executor assumed a 59.7 mm tool. The arm's EEPROM said 0.",
         sub="Then the two tool heads collided mid-board. I moved both bases back and recalibrated each by camera, about 5 min per arm."),
    dict(kind="pair", dur=4.0, srcs=[EV / "2026-11-15/live_demo/frames/09_e5_offset_before_recentre.jpg",
                                     EV / "2026-11-15/live_demo/frames/10_e5_after_recentre.jpg"],
         label="15 Nov · day 6",
         main="First pick-and-place on both arms: 1. e4 e5.",
         sub="The e5 pawn sat 6.4 mm from its square centre (left); a closed-loop re-centre brought it to 2.6 mm (right). About 2.5 mm/s, 2.5 min per move."),
    dict(kind="still", dur=4.0, src=PHOTO / "07_dual_pick_cubes.jpg",
         label="17 Nov · day 8",
         main="Stockfish vs Stockfish: 66 plies, no fault, every pick first try.",
         sub="Mean placement error 1.6 mm, 28.6 s per move. No captures yet: the two reaches did not overlap."),
    dict(kind="video", src=FOOT / "lab_game_start.mp4", ss=60.8, to=64.3, speed=1.0,
         label="From 20 Nov · day 11 · tags off",
         main="No tags. A ResNet-18 reads every square: empty, white or black.",
         sub="The move played is the legal move that best explains all 64 readings, scored with python-chess."),
    dict(kind="stats", dur=5.0, kicker="How the square classifier was trained", rows=[
        ("71,296", "square crops from 54 recordings and 1,114 boards, labelled from the games, none by hand"),
        ("9 → 1", "wrong squares on two unseen games (512 squares), old model to new"),
        ("0 → 67", "of 75 replayed moves read correctly at 30 % light, old model to new")]),
    dict(kind="list", dur=5.0, kicker="Ways to run it · run-chess.ps1", rows=[
        ("Human vs robot", "You play Black with real pieces. The robot plays White, Stockfish skill 0–20."),
        ("Robot vs robot", "Stockfish against Stockfish, one arm per side. 66 plies on 17 Nov."),
        ("Camera only", "You against Stockfish. The camera follows the game, no arm moves."),
        ("Dry run", "A full game on simulated arms and a synthetic camera."),
    ]),
    dict(kind="video", src=FOOT / "lab_game_long.mp4", ss=38.0, to=74.0, speed=8.0,
         label="Lab, 279 mm board · 8x",
         main="Human vs robot. A person plays Black by hand, the robot plays White.",
         sub="The camera takes the human move once the hand leaves the board. 36 s of real time, one take."),
    dict(kind="video", src=FOOT / "lab_game_long.mp4", ss=88.0, to=128.0, speed=8.0,
         label="What broke, 28–29 Nov · 8x",
         main="A loose cable restarted COM6 twice. Now it recovers by itself in ~30 s.",
         sub="Overhead camera: the servo box hid the cup and the calibration went ~40 mm wrong, so the camera went back to the side."),
    dict(kind="still", dur=4.0, src=PHOTO / "09_checkmate_lab.jpg",
         label="29 Nov · day 20",
         main="Checkmate on move 10. The robot, at Stockfish skill 20, wins.",
         sub="Bxa6, Be2 and Bh5 crossed the middle: one arm left the bishop on a shared square, the other finished the move."),
    dict(kind="video", src=SITE / "media/sim_vs_real_side_by_side.mp4", ss=0.0, to=6.875, speed=1.25,
         label="Sim vs real · 1.25x",
         main="The ROSCon capture, replayed from the robot's own numbers.",
         sub="Left: calibrated base poses, inverse kinematics and pick heights from the repo. Right: the phone video warped onto the board plane."),
    dict(kind="video", src=FOOT / "dual_arm_game_handheld.mp4", ss=5.0, to=14.0, speed=2.0,
         label="Both arms · 2x",
         main="Five centre squares are shared: c4, d4, e4, d5, e5.",
         sub="COM6 reaches 34 squares, COM5 35. A move one arm cannot finish is handed over on a shared square."),
    dict(kind="video", src=FOOT / "roscon_topdown_capture.mp4", ss=19.5, to=29.5, speed=2.5,
         label="ROSCon India 2026 · 2.5x",
         main="Live at ROSCon India 2026.",
         sub="A pick gets up to 8 tries before the game pauses. After a Dobot restart the robot recalibrates itself."),
    dict(kind="still", dur=3.0, src=PHOTO / "10_booth.jpg",
         label="ROSCon India 2026",
         main="The booth.",
         sub="Two Dobots, one camera on a pole about 1.28 m up, a 279 mm board."),
    dict(kind="video", src=FOOT / "so101_pick_v2.mp4", ss=8.0, to=18.0, speed=2.0,
         label="In progress · LeRobot SO-101 · 2x",
         main="The SO-101, a later run: this pick and place went through.",
         sub="Computed IK, and a policy learned from about 165 teleop episodes. Better than before, not reliable enough for a full game yet."),
    dict(kind="title", dur=4.0, kicker="Next", size=72,
         title="No cameras. No arms above the board.",
         lines=["Light, reach and loose cables caused most of the failures above. The next build removes both the camera and the overhead arms."]),
    dict(kind="title", dur=3.0, kicker="Code, calibration files and logs",
         title="Puttala Jeevan Kumar",
         lines=["github.com/Jeevang1-epic/chess-robot-dobot",
                "jeevang1-epic.github.io/G1-chess-robot-build-log"]),
]


def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def probe_size(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                          "-of", "json", str(path)], check=True, capture_output=True, text=True).stdout
    s = json.loads(out)["streams"][0]
    return s["width"], s["height"]


def still_frame(seg):
    if seg["kind"] == "title":
        return cards.title_card(seg["kicker"], seg["title"], seg["lines"], seg.get("size", 84))
    if seg["kind"] == "stats":
        return cards.stats_card(seg["kicker"], seg["rows"])
    if seg["kind"] == "list":
        return cards.list_card(seg["kicker"], seg["rows"])
    img, box = cards.caption_layout(seg["label"], seg["main"], seg["sub"])
    if seg["kind"] == "pair":
        media = cards.side_by_side(*(Image.open(p).convert("RGB") for p in seg["srcs"]))
    else:
        media = Image.open(seg["src"])
    return cards.paste_fit(img, media, box)


def render_segment(seg, out, work):
    png = work / (out.stem + ".png")
    if seg["kind"] != "video":
        still_frame(seg).save(png)
        run(["ffmpeg", "-y", "-loop", "1", "-framerate", str(FPS), "-t", str(seg["dur"]), "-i", str(png), *X264, str(out)])
        return seg["dur"]
    img, box = cards.caption_layout(seg["label"], seg["main"], seg["sub"])
    img.save(png)
    w, h, x, y = cards.fit(probe_size(seg["src"]), box)
    dur = (seg["to"] - seg["ss"]) / seg["speed"]
    sharpen = ",unsharp=5:5:0.45" if w > 1.5 * probe_size(seg["src"])[0] else ""
    graph = (f"[1:v]setpts=(PTS-STARTPTS)/{seg['speed']},fps={FPS},scale={w}:{h}:flags=lanczos{sharpen},setsar=1[m];"
             f"[0:v][m]overlay={x}:{y}:shortest=1,format=yuv420p")
    run(["ffmpeg", "-y", "-loop", "1", "-framerate", str(FPS), "-i", str(png),
         "-ss", str(seg["ss"]), "-t", str(seg["to"] - seg["ss"]), "-i", str(seg["src"]),
         "-filter_complex", graph, "-t", f"{dur:.3f}", *X264, str(out)])
    return dur


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(SITE / "media/dobot_journey_linkedin.mp4"))
    ap.add_argument("--work", default=str(SITE / "build/journey"))
    ap.add_argument("--only", type=int, nargs="*")
    args = ap.parse_args()
    work = Path(args.work)
    work.mkdir(parents=True, exist_ok=True)
    parts, total = [], 0.0
    for i, seg in enumerate(SEGMENTS):
        part = work / f"seg{i:02d}.mp4"
        if args.only is None or i in args.only:
            d = render_segment(seg, part, work)
            print(f"seg{i:02d} {seg['kind']:6s} {d:5.2f} s")
        total += seg.get("dur") or (seg["to"] - seg["ss"]) / seg["speed"]
        parts.append(part)
    lst = work / "concat.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
         "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
         "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "96k", "-shortest",
         "-movflags", "+faststart", args.out])
    print(f"total {total:.2f} s -> {args.out}")


if __name__ == "__main__":
    main()
