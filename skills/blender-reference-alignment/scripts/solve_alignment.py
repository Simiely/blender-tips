#!/usr/bin/env python3
"""Solve perspective camera distance and object x/y for a target pixel radius/center."""

import argparse
import json
import math


def parse_res(text):
    w, h = text.lower().split("x")
    return int(w), int(h)


def parse_pair(text):
    x, y = text.split(",")
    return float(x), float(y)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--res", default="1280x720")
    ap.add_argument("--lens", type=float, default=80.0, help="focal length in mm")
    ap.add_argument("--sensor", type=float, default=36.0, help="sensor width in mm")
    ap.add_argument("--obj-radius", type=float, required=True, help="world-space sphere radius")
    ap.add_argument("--target-radius-px", type=float, required=True)
    ap.add_argument("--target-center-px", default="640,360")
    ap.add_argument("--obj-z", type=float, default=0.0)
    args = ap.parse_args()

    res_x, res_y = parse_res(args.res)
    cx, cy = parse_pair(args.target_center_px)
    f_px = args.lens / args.sensor * res_x
    theta = math.atan(args.target_radius_px / f_px)
    d = args.obj_radius / math.sin(theta)
    z_cam = args.obj_z + d
    x = (cx - res_x / 2.0) * d / f_px
    y = -(cy - res_y / 2.0) * d / f_px
    check = f_px * math.tan(math.asin(args.obj_radius / d))

    result = {
        "res": [res_x, res_y],
        "lens_mm": args.lens,
        "sensor_width_mm": args.sensor,
        "f_px": round(f_px, 4),
        "obj_radius": args.obj_radius,
        "target_radius_px": args.target_radius_px,
        "target_center_px": [cx, cy],
        "distance": round(d, 6),
        "camera_z": round(z_cam, 6),
        "object_xyz": [round(x, 6), round(y, 6), args.obj_z],
        "projected_radius_px": round(check, 4),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
