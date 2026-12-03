#!/usr/bin/env python3
"""My swing analyser: pose per frame (MediaPipe Pose Landmarker), strokes found from hitting-wrist speed, a few body
measures per stroke, an annotated video and a CSV. Everything is scaled by torso length (shoulder midpoint to hip
midpoint), which stays steady when the player turns side-on, unlike shoulder width. Written from scratch for this repo.

usage: swing_analyzer.py VIDEO --name NAME [--hand right|left] [--strokes N] [--model PATH] [--out outputs]
"""
import argparse, csv, math, statistics
from pathlib import Path
import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python.vision import PoseLandmarker, PoseLandmarkerOptions, RunningMode

J = dict(ls=11, rs=12, le=13, re=14, lw=15, rw=16, lh=23, rh=24, lk=25, rk=26, la=27, ra=28)
BONES = [("ls", "rs"), ("ls", "le"), ("le", "lw"), ("rs", "re"), ("re", "rw"), ("ls", "lh"), ("rs", "rh"),
         ("lh", "rh"), ("lh", "lk"), ("lk", "la"), ("rh", "rk"), ("rk", "ra")]

def read_poses(video, model):
    cap = cv2.VideoCapture(str(video)); fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    opts = PoseLandmarkerOptions(base_options=BaseOptions(model_asset_path=str(model)), running_mode=RunningMode.VIDEO,
                                 min_pose_detection_confidence=0.5, min_tracking_confidence=0.5)
    poses, frames = [], 0
    with PoseLandmarker.create_from_options(opts) as lm:
        while True:
            ok, img = cap.read()
            if not ok: break
            res = lm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(img, cv2.COLOR_BGR2RGB)), int(frames * 1000 / fps))
            poses.append({k: (p[i].x, p[i].y, p[i].visibility or 0.0) for k, i in J.items()} if res.pose_landmarks and (p := res.pose_landmarks[0]) else None)
            frames += 1
    cap.release()
    return poses, fps

def width(p, a, b): return math.dist(p[a][:2], p[b][:2])
def mid(p, a, b): return ((p[a][0] + p[b][0]) / 2, (p[a][1] + p[b][1]) / 2)
def torso(p): return math.dist(mid(p, "ls", "rs"), mid(p, "lh", "rh"))
def angle(p, a, b, c):
    v1 = (p[a][0] - p[b][0], p[a][1] - p[b][1]); v2 = (p[c][0] - p[b][0], p[c][1] - p[b][1])
    n = math.hypot(*v1) * math.hypot(*v2)
    return math.degrees(math.acos(max(-1, min(1, (v1[0] * v2[0] + v1[1] * v2[1]) / n)))) if n else float("nan")

def wrist_speed(poses, fps, wrist):
    """Hitting-wrist speed in torso lengths per second, smoothed over 5 frames; 0 where the pose is missing."""
    raw = [0.0]
    for a, b in zip(poses, poses[1:]):
        if a and b and torso(b) > 1e-3:
            raw.append(math.dist(a[wrist][:2], b[wrist][:2]) / torso(b) * fps)
        else: raw.append(0.0)
    return [statistics.fmean(raw[max(0, i - 2):i + 3]) for i in range(len(raw))]

def pick_strokes(speed, fps, n, gap_s=0.8):
    """Local maxima, highest first, at least gap_s apart, and above the median speed."""
    floor = statistics.median(speed); gap = int(gap_s * fps)
    cands = sorted((i for i in range(1, len(speed) - 1) if speed[i] >= speed[i - 1] and speed[i] > speed[i + 1] and speed[i] > floor),
                   key=lambda i: -speed[i])
    chosen = []
    for i in cands:
        if all(abs(i - j) >= gap for j in chosen): chosen.append(i)
        if len(chosen) == n: break
    return sorted(chosen)

def turn_from_foreshortening(poses, lo, hi, a, b):
    """Rotation estimated from how much a body segment's apparent width shrinks: arccos(p10/p90) over the window
    (percentiles rather than min/max, so one bad frame can't fake a full turn)."""
    ws = [width(p, a, b) / torso(p) for p in poses[lo:hi] if p and torso(p) > 1e-3]
    if len(ws) < 5: return float("nan")
    q = statistics.quantiles(ws, n=10)
    return math.degrees(math.acos(min(1.0, q[0] / q[-1]))) if q[-1] > 0 else float("nan")

def measure(poses, speed, fps, peaks, hand):
    w = "rw" if hand == "right" else "lw"; win = int(0.6 * fps); rows = []
    for k, i in enumerate(peaks, 1):
        p = poses[i]
        if not p: continue
        sw = torso(p); hip = mid(p, "lh", "rh")
        lo, hi = max(0, i - win), min(len(poses), i + win)
        rows.append({"stroke": k, "time_s": round(i / fps, 2), "wrist_speed_torso_per_s": round(speed[i], 2),
                     "shoulder_turn_deg": round(turn_from_foreshortening(poses, lo, hi, "ls", "rs"), 1),
                     "hip_turn_deg": round(turn_from_foreshortening(poses, lo, hi, "lh", "rh"), 1),
                     "knee_flex_deg": round(180 - min(angle(p, "lh", "lk", "la"), angle(p, "rh", "rk", "ra")), 1),
                     "wrist_side_torso": round((p[w][0] - hip[0]) / sw, 2) if sw else float("nan"),
                     "wrist_above_hip_torso": round((hip[1] - p[w][1]) / sw, 2) if sw else float("nan")})
    return rows

def annotate(video, out, poses, speed, peaks):
    cap = cv2.VideoCapture(str(video)); fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    W, H = int(cap.get(3)), int(cap.get(4)); vw = cv2.VideoWriter(str(out), cv2.VideoWriter_fourcc(*"mp4v"), fps, (W, H))
    top = max(speed) or 1; done = 0
    for i, p in enumerate(poses):
        ok, img = cap.read()
        if not ok: break
        if p:
            for a, b in BONES:
                if p[a][2] > 0.4 and p[b][2] > 0.4:
                    cv2.line(img, (int(p[a][0] * W), int(p[a][1] * H)), (int(p[b][0] * W), int(p[b][1] * H)), (255, 160, 0), 2, cv2.LINE_AA)
        done += i in peaks
        cv2.rectangle(img, (10, H - 30), (10 + int(200 * speed[i] / top), H - 15), (0, 0, 255) if i in peaks else (0, 200, 255), -1)
        cv2.putText(img, f"strokes {done}/{len(peaks)}", (10, H - 40), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        vw.write(img)
    cap.release(); vw.release()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video", type=Path); ap.add_argument("--name", required=True); ap.add_argument("--hand", default="right", choices=["right", "left"])
    ap.add_argument("--strokes", type=int, default=20); ap.add_argument("--model", type=Path, default=Path.home() / ".nw-tennis/pose_landmarker.task")
    ap.add_argument("--out", type=Path, default=Path("outputs")); a = ap.parse_args(); a.out.mkdir(exist_ok=True)
    poses, fps = read_poses(a.video, a.model)
    speed = wrist_speed(poses, fps, "rw" if a.hand == "right" else "lw")
    peaks = pick_strokes(speed, fps, a.strokes)
    rows = measure(poses, speed, fps, peaks, a.hand)
    with open(a.out / f"{a.name}_strokes.csv", "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0])); wr.writeheader(); wr.writerows(rows)
    annotate(a.video, a.out / f"{a.name}_annotated.mp4", poses, speed, peaks)
    seen = sum(p is not None for p in poses)
    print(f"{a.name}: {len(poses)} frames at {fps:.0f} fps, pose found in {seen} ({100 * seen / len(poses):.0f}%), {len(rows)} strokes")

if __name__ == "__main__":
    main()
