"""Project a virtual ball onto the four-frame box sequence."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
import numpy as np


def read_image(path, mode):
    # Decode bytes so non-ASCII paths also work on Windows.
    image = cv2.imdecode(np.fromfile(path, dtype=np.uint8), mode)
    if image is None:
        raise ValueError(f"Cannot decode {path}")
    return image


def write_png(path, image):
    ok, encoded = cv2.imencode(".png", image)
    if not ok:
        raise OSError(f"Cannot encode {path}")
    encoded.tofile(path)


def draw_ball(image, mask, camera, pose, ball, radius):
    """Composite in BGR, using center depth only where the box mask overlaps."""
    view = np.asarray(pose["T_camera_from_world"], dtype=float)
    box = np.asarray(pose["T_world_from_object"], dtype=float)
    center = view[:3] @ np.append(ball["ball_center_world_m"], 1.0)
    depth = center[2]
    if not np.isfinite(center).all() or depth <= 0:
        return image

    u, v, _ = camera @ center / depth
    radius_px = camera[0, 0] * radius / depth
    if radius_px <= 0:
        raise ValueError("The projected radius must be positive")

    # A subpixel edge keeps the small ball visible as it moves between pixels.
    y, x = np.ogrid[:image.shape[0], :image.shape[1]]
    dx, dy = (x - u) / radius_px, (y - v) / radius_px
    distance = np.hypot(dx, dy)
    opacity = np.clip((1 - distance) * radius_px + 0.5, 0, 1)
    box_depth = view[2] @ box[:, 3]
    if depth >= box_depth:
        opacity[mask != 0] = 0

    # Light the cyan sphere from the upper left in camera space.
    nz = np.sqrt(np.maximum(0, 1 - distance**2))
    light = np.clip(0.8 * nz - 0.36 * dx - 0.48 * dy, 0, 1)
    color = np.array([255, 224, 20]) * (0.45 + 0.55 * light[..., None])
    alpha = opacity[..., None]
    return np.rint(image * (1 - alpha) + color * alpha).astype(np.uint8)


def render(run, scene):
    sequence = json.loads((run / "sequence.json").read_text(encoding="utf-8"))
    motion = json.loads((run / "motion.json").read_text(encoding="utf-8"))
    simulation = json.loads((run / "simulation.json").read_text(encoding="utf-8"))
    camera = np.asarray(motion["K"], dtype=float)
    size = (sequence["width"], sequence["height"])
    if size != (scene["width"], scene["height"]) or sequence["frame_count"] != 4:
        raise ValueError("Expected four frames matching the scene dimensions")

    frames = []
    tracks = zip(sequence["frames"], motion["frames"], simulation["frames"], strict=True)
    for index, (source, pose, ball) in enumerate(tracks):
        if not (source["frame_id"] == pose["frame_id"] == ball["frame_id"] == index):
            raise ValueError(f"Misaligned input tracks at frame {index}")
        image = read_image(run / source["image"], cv2.IMREAD_COLOR)
        if image.shape[:2] != size[::-1]:
            raise ValueError(f"Unexpected image size at frame {index}")
        valid = source["mask_valid"] and pose["object_valid"] and pose["camera_valid"] and ball["valid"]
        if valid:
            mask = read_image(run / source["mask"], cv2.IMREAD_GRAYSCALE)
            if mask.shape != image.shape[:2]:
                raise ValueError(f"Mask size differs from image at frame {index}")
            image = draw_ball(image, mask, camera, pose, ball, simulation["ball_radius_m"])
        frames.append(image)
    if len(frames) != 4:
        raise ValueError("Four frames are required for the 2x2 preview")

    with TemporaryDirectory(dir=run) as directory:
        stage = Path(directory)
        video = cv2.VideoWriter(
            str(stage / "composite.avi"), cv2.VideoWriter_fourcc(*"MJPG"), sequence["fps"], size
        )
        if not video.isOpened():
            raise OSError("Cannot open the MJPEG video writer")
        try:
            for index, frame in enumerate(frames):
                write_png(stage / f"{index:06}.png", frame)
                video.write(frame)
        finally:
            video.release()
        preview = np.vstack((np.hstack(frames[:2]), np.hstack(frames[2:])))
        write_png(stage / "preview.png", preview)
        rendered = run / "rendered"
        rendered.mkdir(exist_ok=True)
        for frame_path in stage.glob("[0-9]*.png"):
            frame_path.replace(rendered / frame_path.name)
        for filename in ("composite.avi", "preview.png"):
            (stage / filename).replace(run / filename)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--scene", type=Path, required=True)
    args = parser.parse_args()
    render(args.run, json.loads(args.scene.read_text(encoding="utf-8")))
