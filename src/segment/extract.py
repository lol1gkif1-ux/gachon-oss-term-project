"""Track a selected, saturated color and write binary masks for each frame."""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np


def write_png(path, image):
    path.parent.mkdir(parents=True, exist_ok=True)
    ok, encoded = cv2.imencode(".png", image)
    if not ok:
        raise OSError("Could not encode PNG: {}".format(path))
    encoded.tofile(str(path))


def components(binary):
    count, labels, stats, centers = cv2.connectedComponentsWithStats(
        binary.astype(np.uint8), 8
    )
    return [
        (int(stats[i, cv2.CC_STAT_AREA]), centers[i], labels == i)
        for i in range(1, count)
    ]


def extract(video, bbox, run):
    x, y, width, height = bbox
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise ValueError("Cannot open video: {}".format(video))

    frames = []
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            frames.append(frame)
    finally:
        cap.release()
    if not frames:
        raise ValueError("Video contains no decodable frames")

    h, w = frames[0].shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(w, x + width), min(h, y + height)
    if x0 >= x1 or y0 >= y1:
        raise ValueError("Selection bounding box is outside the video")

    first_hsv = cv2.cvtColor(frames[0], cv2.COLOR_BGR2HSV)
    selection = first_hsv[y0:y1, x0:x1]
    # Saturation separates the orange object from the gray checkerboard.
    samples = selection[(selection[:, :, 1] >= 100) & (selection[:, :, 2] >= 50)]
    if len(samples) == 0:
        raise ValueError("No saturated pixels found inside the selection box")
    target_hue = float(np.median(samples[:, 0]))
    target_sat = float(np.median(samples[:, 1]))
    sat_floor = max(80.0, target_sat * 0.62)
    hue_tolerance = 6.0

    run = Path(run)
    sequence = {
        "width": w,
        "height": h,
        "fps": float(cap.get(cv2.CAP_PROP_FPS)) or 10.0,
        "frame_count": len(frames),
        "frames": [],
    }
    previous_center = None
    for index, frame in enumerate(frames):
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        hue_distance = np.abs(hsv[:, :, 0].astype(np.float32) - target_hue)
        hue_distance = np.minimum(hue_distance, 180.0 - hue_distance)
        candidate = (
            (hue_distance <= hue_tolerance)
            & (hsv[:, :, 1] >= sat_floor)
            & (hsv[:, :, 2] >= 50)
        )

        blobs = components(candidate)
        selected = None
        if index == 0:
            # The initial box anchors the desired connected component.
            for area, center, mask in blobs:
                if mask[y0:y1, x0:x1].any() and (selected is None or area > selected[0]):
                    selected = (area, center, mask)
        elif blobs:
            # Follow the same colored object by proximity, preferring substantial blobs.
            selected = max(
                blobs,
                key=lambda item: item[0]
                / (1.0 + np.linalg.norm(item[1] - previous_center) / max(w, h)),
            )

        valid = selected is not None and selected[0] > 0
        mask = (selected[2].astype(np.uint8) * 255) if valid else np.zeros((h, w), np.uint8)
        if valid:
            previous_center = selected[1]

        image_rel = "frames/{:06d}.png".format(index)
        mask_rel = "masks/{:06d}.png".format(index)
        write_png(run / image_rel, frame)
        write_png(run / mask_rel, mask)
        sequence["frames"].append(
            {
                "frame_id": index,
                "t_s": index / sequence["fps"],
                "image": image_rel,
                "mask": mask_rel,
                "mask_valid": bool(valid),
            }
        )

    run.mkdir(parents=True, exist_ok=True)
    (run / "sequence.json").write_text(
        json.dumps(sequence, indent=2) + "\n", encoding="utf-8"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", required=True, type=Path)
    parser.add_argument("--bbox", required=True, nargs=4, type=int, metavar=("X", "Y", "W", "H"))
    parser.add_argument("--scene", required=True, type=Path, help="Scene configuration (reserved for shared interface)")
    parser.add_argument("--run", required=True, type=Path)
    args = parser.parse_args()
    extract(args.video, args.bbox, args.run)


if __name__ == "__main__":
    main()
