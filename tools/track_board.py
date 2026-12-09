"""Board-plane homography for every frame of a handheld clip, chained to one hand-marked reference frame."""
import argparse
import json

import cv2
import numpy as np

FRAME_MM = 144.5


def features(orb, frame):
    g = cv2.createCLAHE(2.0, (8, 8)).apply(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))
    return orb.detectAndCompute(g, None)


def match(bf, ka, da, kb, db):
    pairs = [p for p, q in (m for m in bf.knnMatch(da, db, k=2) if len(m) == 2) if p.distance < 0.78 * q.distance]
    if len(pairs) < 25:
        return None, 0
    a = np.float32([ka[m.queryIdx].pt for m in pairs])
    b = np.float32([kb[m.trainIdx].pt for m in pairs])
    h, inl = cv2.findHomography(a, b, cv2.RANSAC, 2.5)
    return h, int(inl.sum()) if inl is not None else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("out")
    ap.add_argument("--start", type=float, required=True)
    ap.add_argument("--end", type=float, required=True)
    ap.add_argument("--ref-time", type=float, required=True)
    ap.add_argument("--dump-ref", help="write the reference frame to this image and stop")
    ap.add_argument("--ref-corners", type=float, nargs=8, default=[0] * 8,
                    help="outer board frame in the reference frame, px: h1-side, h8-side, a8-side, a1-side corners")
    a = ap.parse_args()

    ref_px = np.float32(a.ref_corners).reshape(4, 2)
    board_mm = np.float32([[FRAME_MM, -FRAME_MM], [FRAME_MM, FRAME_MM], [-FRAME_MM, FRAME_MM], [-FRAME_MM, -FRAME_MM]])
    hb = cv2.getPerspectiveTransform(ref_px, board_mm)
    orb, bf = cv2.ORB_create(4000, fastThreshold=10), cv2.BFMatcher(cv2.NORM_HAMMING)

    cap = cv2.VideoCapture(a.video)
    fps = cap.get(cv2.CAP_PROP_FPS)
    clip = []
    i = 0
    while True:
        ok, f = cap.read()
        if not ok or i / fps > a.end:
            break
        if i == round(a.ref_time * fps):
            ref = f
        if i / fps >= a.start:
            clip.append((i, f))
        i += 1
    if a.dump_ref:
        cv2.imwrite(a.dump_ref, ref)
        return
    kr, dr = features(orb, ref)
    frames, prev = [], None
    for i, f in clip:
        k, d = features(orb, f)
        h, n = match(bf, k, d, kr, dr)
        if (h is None or n < 60) and prev is not None:
            h2, n2 = match(bf, k, d, prev[0], prev[1])
            if h2 is not None and n2 > n:
                h, n = prev[2] @ h2, n2
        if h is None:
            h = prev[2]
        prev = (k, d, h)
        frames.append({"index": i, "t": round(i / fps, 4), "inliers": n, "H": (hb @ h).tolist()})
    json.dump({"video": a.video, "fps": fps, "frames": frames}, open(a.out, "w"))
    inl = sorted(f["inliers"] for f in frames)
    print(f"{len(frames)} frames, inliers min {inl[0]} median {inl[len(inl) // 2]}")


if __name__ == "__main__":
    main()
