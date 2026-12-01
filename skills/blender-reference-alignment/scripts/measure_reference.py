#!/usr/bin/env python3
"""Measure radial brightness profile and candidate radii from a reference image."""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image


def parse_pair(text):
    x, y = text.split(",")
    return float(x), float(y)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("--center", help="center pixel as x,y; omit to auto-estimate")
    ap.add_argument("--bins", type=int, default=20, help="radial bin width in pixels")
    ap.add_argument("--out", help="optional JSON output path")
    args = ap.parse_args()

    im = Image.open(args.image).convert("RGB")
    w, h = im.size
    a = np.asarray(im, dtype=np.float32) / 255.0
    lum = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]

    if args.center:
        cx, cy = parse_pair(args.center)
        mode = "manual"
    else:
        small = np.asarray(im.convert("L").resize((max(1, w // 4), max(1, h // 4))), dtype=np.float32) / 255.0
        threshold = max(0.08, float(np.percentile(small, 99.0)))
        ys, xs = np.where(small >= threshold)
        cx, cy = (xs.mean() * 4.0, ys.mean() * 4.0) if len(xs) else (w / 2.0, h / 2.0)
        mode = "auto"

    yy, xx = np.indices((h, w), dtype=np.float32)
    r = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    max_r = min(w, h) / 2.0

    profile = []
    for r0 in np.arange(0, max_r, args.bins):
        m = (r >= r0) & (r < r0 + args.bins)
        if not np.any(m):
            continue
        profile.append({
            "r": int(r0),
            "mean": round(float(lum[m].mean()), 5),
            "max": round(float(lum[m].max()), 5),
        })

    means = np.array([p["mean"] for p in profile])
    peak_idx = int(np.argmax(means))
    peak = profile[peak_idx]
    nonzero = np.where(means > 0.005)[0]
    core = profile[int(nonzero[0])] if len(nonzero) else profile[0]
    after_peak = np.where(means[peak_idx:] <= means[peak_idx] * 0.10)[0]
    outer = profile[peak_idx + int(after_peak[0])] if len(after_peak) else profile[-1]

    result = {
        "image": str(Path(args.image)),
        "size": [w, h],
        "center": [round(cx, 2), round(cy, 2)],
        "center_mode": mode,
        "bin_px": args.bins,
        "candidates": {
            "dark_core_edge": core,
            "bright_ring_peak": peak,
            "outer_10pct": outer,
        },
        "profile": profile,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.out:
        Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
