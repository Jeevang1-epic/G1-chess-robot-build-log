"""Sim vs real for the ROSCon capture leg: sim_clip, real_clip, side-by-side mp4/gif and a synced keyframe pair."""
import argparse
import json
import math
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import capture_leg as leg
from scene import ARMS, CFG, CUP_ABOVE_BOARD_MM, FORE_MM, H, HALF, NAME, RELAY, REAR_MM, SITE, W, A, chain_board, square_xy, to_px

K = 2
FPS = 30
FONTS = Path("/usr/share/fonts/truetype")
INK, MUTED, TABLE = (28, 28, 26), (118, 116, 110), (232, 230, 225)
DARK, LIGHT, EDGE = (40, 40, 38), (244, 243, 238), (176, 170, 86)
COL = {"right": (42, 111, 214), "left": (31, 143, 80)}
SHARED = (184, 50, 155)


def font(name, size):
    for p in FONTS.rglob(name):
        return ImageFont.truetype(str(p), size * K)
    return ImageFont.load_default()


MONO, MONO_B = font("JetBrainsMono-Regular.ttf", 17), font("JetBrainsMono-Bold.ttf", 17)
SANS, SANS_S = font("Inter-SemiBold.ttf", 15), font("Inter-Regular.ttf", 13)


def P(x, y):
    return to_px(x, y, K)


def poly(d, pts, **kw):
    d.polygon([P(*p) for p in pts], **kw)


def link(d, a, b, width_mm, fill, outline=None):
    a, b = np.asarray(a, float), np.asarray(b, float)
    v = b - a
    n = np.array([-v[1], v[0]]) / (np.linalg.norm(v) + 1e-9) * width_mm / 2
    poly(d, [a + n, b + n, b - n, a - n], fill=fill, outline=outline)
    for c in (a, b):
        r = width_mm / 2 * 1.6 * K
        x, y = P(*c)
        d.ellipse([x - r, y - r, x + r, y + r], fill=fill, outline=outline)


def circle(d, c, r_mm, **kw):
    x, y = P(*c)
    r = r_mm * 1.6 * K
    d.ellipse([x - r, y - r, x + r, y + r], **kw)


def dashed_circle(d, c, r_mm, fill, n=120):
    for i in range(0, n, 2):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        d.line([P(c[0] + r_mm * math.cos(a0), c[1] + r_mm * math.sin(a0)),
                P(c[0] + r_mm * math.cos(a1), c[1] + r_mm * math.sin(a1))], fill=fill, width=K)


def cup_path():
    pts = []
    for t in np.arange(11.70, 18.30, 0.02):
        pts.append(chain_board(leg.SIDE, leg.state(t)["flange"])["cup"])
    return pts


def base_layer():
    im = Image.new("RGB", (W * K, H * K), TABLE)
    d = ImageDraw.Draw(im)
    for side, arm in ARMS.items():
        tint = tuple(int(0.45 * c + 0.55 * t) for c, t in zip(COL[side], TABLE))
        dashed_circle(d, arm.c["axis"], CFG["limits"]["max_flange_radius_mm"] + arm.tool, tint)
    sq = 2 * HALF / 8
    for f in range(8):
        for r in range(8):
            x0, y0 = -HALF + f * sq, -HALF + r * sq
            poly(d, [(x0, y0), (x0 + sq, y0), (x0 + sq, y0 + sq), (x0, y0 + sq)], fill=DARK if (f + r) % 2 == 0 else LIGHT)
    e = HALF + 3
    d.line([P(e, -e), P(e, e), P(-e, e), P(-e, -e), P(e, -e)], fill=EDGE, width=2 * K)
    for name in RELAY:
        x, y = square_xy(name)
        h = sq / 2 - 2.5
        d.line([P(x - h, y - h), P(x + h, y - h), P(x + h, y + h), P(x - h, y + h), P(x - h, y - h)], fill=SHARED, width=2 * K)
    for tag, (x, y) in CFG["board_anchors_mm"].items():
        poly(d, [(x - 12, y - 12), (x + 12, y - 12), (x + 12, y + 12), (x - 12, y + 12)], fill=(20, 20, 20))
        poly(d, [(x - 6, y - 6), (x + 6, y - 6), (x + 6, y + 6), (x - 6, y + 6)], fill=(235, 235, 235))
    for i, fl in enumerate("abcdefgh"):
        x, y = P(-HALF + (i + 0.5) * sq, -HALF - 9)
        d.text((x, y), fl, font=SANS_S, fill=MUTED, anchor="mm")
    for i in range(8):
        x, y = P(-HALF - 9, -HALF + (i + 0.5) * sq)
        d.text((x, y), str(i + 1), font=SANS_S, fill=MUTED, anchor="mm")
    for side, arm in ARMS.items():
        ax = np.array(arm.c["axis"])
        yaw = math.radians(arm.c["yaw"])
        u, v = np.array([math.cos(yaw), math.sin(yaw)]), np.array([-math.sin(yaw), math.cos(yaw)])
        s = 79.0
        poly(d, [ax + (-u - v) * s, ax + (u - v) * s, ax + (u + v) * s, ax + (-u + v) * s], fill=(250, 250, 248), outline=(190, 188, 182))
        circle(d, ax, 52, fill=(238, 237, 233), outline=(200, 198, 192))
        lx, ly = P(*(ax - u * 64))
        d.text((lx, ly), f"{NAME[side]}  base axis ({arm.c['axis'][0]:.1f}, {arm.c['axis'][1]:.1f}) mm",
               font=SANS_S, fill=COL[side], anchor="mm")
    pts = cup_path()
    for a, b in zip(pts[::2], pts[2::2]):
        d.line([P(*a), P(*b)], fill=(150, 148, 140), width=K)
    return im


def draw_arm(d, side, flange):
    c = chain_board(side, flange)
    link(d, c["axis"], c["elbow"], 30, (64, 64, 62), (30, 30, 30))
    link(d, c["elbow"], c["flange"], 22, (52, 52, 50), (24, 24, 24))
    link(d, c["flange"], c["cup"], 16, (36, 36, 34))
    return c


def draw_piece(d, xy, lifted=False):
    s = 12.5 if not lifted else 13.5
    poly(d, [(xy[0] - s, xy[1] - s), (xy[0] + s, xy[1] - s), (xy[0] + s, xy[1] + s), (xy[0] - s, xy[1] + s)],
         fill=(22, 22, 22), outline=(120, 120, 120))


def elevation(d, origin, c, carrying):
    ox, oy = origin
    s = 0.62 * K
    box = [ox - 18 * K, oy - 200 * K, ox + 290 * K, oy + 16 * K]
    d.rectangle(box, fill=(248, 247, 243), outline=(200, 198, 192), width=K)
    d.text((ox - 10 * K, oy - 196 * K), f"{NAME[leg.SIDE]} side view  (r, z)", font=SANS_S, fill=MUTED)
    j1, j2, j3 = c["j"]
    zb = -CUP_ABOVE_BOARD_MM - 40.0

    def q(r, z):
        return ox + r * s, oy - (z - zb) * s - 10 * K

    d.line([q(-20, zb), q(400, zb)], fill=(150, 148, 140), width=K)
    d.rectangle([*q(-28, 40), *q(28, zb)], fill=(236, 235, 231), outline=(190, 188, 182))
    el = (REAR_MM * math.sin(math.radians(j2)), REAR_MM * math.cos(math.radians(j2)))
    fl = (el[0] + FORE_MM * math.cos(math.radians(j3)), el[1] - FORE_MM * math.sin(math.radians(j3)))
    tip = (fl[0] + ARMS[leg.SIDE].tool, fl[1] - 40.0)
    d.line([q(0, 0), q(*el)], fill=(64, 64, 62), width=9 * K)
    d.line([q(*el), q(*fl)], fill=(52, 52, 50), width=7 * K)
    d.line([q(*fl), q(fl[0] + ARMS[leg.SIDE].tool, fl[1]), q(*tip)], fill=(36, 36, 34), width=4 * K)
    for p in ((0, 0), el, fl):
        x, y = q(*p)
        d.ellipse([x - 4 * K, y - 4 * K, x + 4 * K, y + 4 * K], fill=COL[leg.SIDE])
    if carrying:
        x, y = q(*tip)
        d.rectangle([x - 8 * K, y, x + 8 * K, y + leg.top * s], fill=(22, 22, 22))


def hud(d, t, st, c):
    x, y = 14 * K, 14 * K
    lines = [(f"SIM  exact geometry", MONO_B, INK),
             (f"t {t:6.2f} s   {NAME[leg.SIDE]}: {st['phase']}", MONO, INK),
             (f"cup  x {c['cup'][0]:6.1f}  y {c['cup'][1]:6.1f} mm", MONO, INK),
             (f"flange z {c['z']:6.1f}  cup +{c['z'] + CUP_ABOVE_BOARD_MM:5.1f} mm", MONO, INK),
             (f"J1 {c['j'][0]:6.1f}  J2 {c['j'][1]:5.1f}  J3 {c['j'][2]:5.1f} deg", MONO, INK),
             (f"suction {'ON' if st['suction'] else 'off'}", MONO, COL[leg.SIDE] if st["suction"] else MUTED)]
    for text, f, col in lines:
        d.text((x, y), text, font=f, fill=col)
        y += 23 * K


def sim_frame(base, t, detailed):
    im = base.copy()
    d = ImageDraw.Draw(im)
    st = leg.state(t)
    h = ARMS["right"].home
    draw_arm(d, "right", np.array([h["x_mm"], h["y_mm"], h["z_mm"]]))
    xy, where = leg.piece_xy(t)
    if where != "cup":
        draw_piece(d, xy)
    c = draw_arm(d, leg.SIDE, st["flange"])
    if where == "cup":
        draw_piece(d, c["cup"], lifted=True)
    circle(d, c["cup"], 7, fill=COL[leg.SIDE] if st["suction"] else (250, 250, 250), outline=(20, 20, 20))
    if detailed:
        hud(d, t, st, c)
        elevation(d, (W * K - 300 * K, H * K - 24 * K), c, where == "cup")
    else:
        d.text((14 * K, 12 * K), "SIM", font=MONO_B, fill=INK)
    return im.resize((W, H), Image.LANCZOS)


class Real:
    def __init__(self, video, track, window):
        data = json.loads(Path(track).read_text())
        hs = {f["index"]: f["H"] for f in data["frames"]}
        cap = cv2.VideoCapture(str(video))
        self.frames, i = [], 0
        while True:
            ok, f = cap.read()
            if not ok or i / data["fps"] > window[1] + 0.1:
                break
            if i in hs and i / data["fps"] >= window[0] - 0.1:
                self.frames.append((i / data["fps"], f, hs[i]))
            i += 1
        self.times = np.array([x[0] for x in self.frames])

    def frame(self, t, detailed):
        tf, f, h = self.frames[int(np.argmin(np.abs(self.times - t)))]
        r = cv2.warpPerspective(f, A @ np.array(h), (W, H), flags=cv2.INTER_CUBIC, borderValue=(26, 26, 26))
        im = Image.fromarray(cv2.cvtColor(r, cv2.COLOR_BGR2RGB))
        d = ImageDraw.Draw(im)
        small = lambda f: f.font_variant(size=f.size // K)  # noqa: E731
        if detailed:
            d.rectangle([8, 8, 560, 86], fill=(18, 18, 18))
            d.text((16, 14), "REAL  ROSCon India 2026, phone video", font=small(MONO_B), fill=(240, 240, 236))
            d.text((16, 37), f"t {t:6.2f} s   rectified to the board plane", font=small(MONO), fill=(200, 200, 196))
            d.text((16, 60), "one homography per frame (ORB + RANSAC)", font=small(MONO), fill=(160, 160, 156))
        else:
            d.rectangle([8, 8, 72, 34], fill=(18, 18, 18))
            d.text((14, 11), "REAL", font=small(MONO_B), fill=(240, 240, 236))
        return im


def writer(path, size, crf=18):
    return subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}",
                             "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", str(crf),
                             "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(path)], stdin=subprocess.PIPE)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", default=SITE / "footage/roscon_topdown_capture.mp4")
    ap.add_argument("--track", default=SITE / "build/roscon_board_H.json")
    ap.add_argument("--out", default=SITE / "media")
    ap.add_argument("--key", type=float, default=15.40)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(exist_ok=True)
    base = base_layer()
    real = Real(a.video, a.track, leg.CLIP)
    sbs_w, sbs_h = W * 2 + 12, H
    ws = {"sim": writer(out / "sim_clip.mp4", (W, H)), "real": writer(out / "real_clip.mp4", (W, H)),
          "sbs": writer(out / "sim_vs_real_side_by_side.mp4", (sbs_w, sbs_h))}
    t0, t1 = leg.CLIP
    key_done = False
    for t in np.arange(t0, t1, 1 / FPS):
        sim_c, real_c = sim_frame(base, t, False), real.frame(t, False)
        sim_d, real_d = sim_frame(base, t, True), real.frame(t, True)
        sbs = Image.new("RGB", (sbs_w, sbs_h), (250, 250, 248))
        sbs.paste(sim_d, (0, 0))
        sbs.paste(real_d, (W + 12, 0))
        ws["sim"].stdin.write(sim_c.tobytes())
        ws["real"].stdin.write(real_c.tobytes())
        ws["sbs"].stdin.write(sbs.tobytes())
        if not key_done and t >= a.key:
            sim_c.save(out / "sim_frame.png")
            real_c.save(out / "real_frame.png")
            sbs.save(SITE / "build/sbs_key.png")
            key_done = True
    for w in ws.values():
        w.stdin.close()
        w.wait()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out / "sim_vs_real_side_by_side.mp4"), "-vf",
                    "fps=12,scale=1100:-2:flags=lanczos,split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];"
                    "[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle",
                    "-loop", "0", str(out / "sim_vs_real_side_by_side.gif")], check=True)


if __name__ == "__main__":
    main()
