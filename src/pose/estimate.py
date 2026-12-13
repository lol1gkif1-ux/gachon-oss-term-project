"""Estimate the box x from masks and a COLMAP text camera, then push the virtual ball.

Usage (from the repository root):
    python -m src.pose.estimate --run RUN --scene SCENE

Reads RUN/sequence.json and its masks, the PINHOLE camera and per-image poses in
scene["colmap_dir"], and writes RUN/motion.json and RUN/simulation.json.
"""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np


ROOT = Path(__file__).resolve().parents[2]
CAMERA_SOURCE = "colmap_text_synthetic"
OBJECT_SOURCE = "mask_plane_x"


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, document):
    Path(path).write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def read_mask(path):
    # imdecode also handles Windows paths containing Korean characters.
    pixels = cv2.imdecode(np.fromfile(str(path), dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
    if pixels is None:
        raise ValueError(f"Cannot decode mask {path}")
    return pixels


def data_lines(path):
    """Lines of a COLMAP text file without comment lines (empty lines are kept)."""
    return [line for line in Path(path).read_text(encoding="utf-8").splitlines()
            if not line.lstrip().startswith("#")]


def read_pinhole_K(cameras_txt):
    """Return {camera_id: K} with the principal point moved to the pixel-center convention."""
    cameras = {}
    for line in data_lines(cameras_txt):
        tokens = line.split()
        if not tokens:
            continue
        camera_id, model = int(tokens[0]), tokens[1]
        if model != "PINHOLE":
            raise ValueError(f"Camera {camera_id}: expected PINHOLE, got {model}")
        fx, fy, cx, cy = map(float, tokens[4:8])
        # COLMAP puts the origin at the top-left pixel corner; OpenCV at its center.
        cameras[camera_id] = np.array([[fx, 0.0, cx - 0.5], [0.0, fy, cy - 0.5], [0.0, 0.0, 1.0]])
    return cameras


def quaternion_to_rotation(qw, qx, qy, qz):
    q = np.array([qw, qx, qy, qz], dtype=float)
    w, x, y, z = q / np.linalg.norm(q)
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
        [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
        [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)],
    ])


def read_images(images_txt):
    """Return {image name: (camera_id, 4x4 world->camera)}.

    Each image takes two lines: the pose line and its POINTS2D line (possibly empty).
    """
    images = {}
    lines = data_lines(images_txt)
    index = 0
    while index < len(lines):
        tokens = lines[index].split()
        if len(tokens) < 10:
            index += 1
            continue
        qw, qx, qy, qz, tx, ty, tz = map(float, tokens[1:8])
        transform = np.eye(4)
        transform[:3, :3] = quaternion_to_rotation(qw, qx, qy, qz)
        transform[:3, 3] = [tx, ty, tz]
        images[" ".join(tokens[9:])] = (int(tokens[8]), transform)
        index += 2  # skip the POINTS2D line
    return images


def find_image(images, name):
    if name in images:
        return images[name]
    matches = [value for key, value in images.items() if Path(key).name == Path(name).name]
    return matches[0] if len(matches) == 1 else None


def project(K, T_camera_from_world, point_world):
    camera = T_camera_from_world @ np.append(point_world, 1.0)
    pixel = K @ camera[:3]
    return pixel[:2] / pixel[2]


def silhouette_mid_u(x, K, T_camera_from_world, box_size):
    """Midpoint u of the leftmost and rightmost projected corners of the box centered at x."""
    half = np.asarray(box_size, dtype=float) / 2.0
    center = np.array([x, 0.0, half[2]])
    us = [project(K, T_camera_from_world, center + half * np.array([sx, sy, sz]))[0]
          for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    return (min(us) + max(us)) / 2.0


def estimate_box_x(mask, K, T_camera_from_world, box_size):
    """Box-center x from the midpoint u of the mask's left/right extremes.

    1. Card formula: the camera depth does not change along world X, so u is affine in x:
       x = (u - u0) / (u1 - u0) for the projections u0, u1 of (0, 0, z) and (1, 0, z).
    2. Refinement: the silhouette's extremes come from the box's nearest corners, not
       from its center depth, which biases step 1 (0.044 m on the example's last frame).
       Bisect x so the projected box corners have the same left/right midpoint as the mask.
    """
    columns = np.flatnonzero((mask > 0).any(axis=0))
    if columns.size == 0:
        return None
    u = (columns[0] + columns[-1]) / 2.0
    z = box_size[2] / 2.0
    u0 = project(K, T_camera_from_world, np.array([0.0, 0.0, z]))[0]
    u1 = project(K, T_camera_from_world, np.array([1.0, 0.0, z]))[0]
    if abs(u1 - u0) < 1e-9:
        return None
    x = (u - u0) / (u1 - u0)

    sign = 1.0 if u1 > u0 else -1.0
    low, high = x - 1.0, x + 1.0
    if sign * (silhouette_mid_u(low, K, T_camera_from_world, box_size) - u) > 0 or \
            sign * (silhouette_mid_u(high, K, T_camera_from_world, box_size) - u) < 0:
        return float(x)  # outside the bracket: keep the card estimate
    for _ in range(50):
        mid = (low + high) / 2.0
        if sign * (silhouette_mid_u(mid, K, T_camera_from_world, box_size) - u) < 0:
            low = mid
        else:
            high = mid
    return float((low + high) / 2.0)


def box_pose(x, z):
    pose = np.eye(4)
    pose[0, 3] = x
    pose[2, 3] = z
    return pose


def matrix(values):
    return [[round(float(v), 9) + 0.0 for v in row] for row in values]


def estimate_motion(run, scene):
    sequence = load_json(run / "sequence.json")
    colmap = ROOT / scene["colmap_dir"]
    cameras = read_pinhole_K(colmap / "cameras.txt")
    images = read_images(colmap / "images.txt")
    box_size = [float(v) for v in scene["box_size_m"]]
    box_z = box_size[2] / 2.0

    K_out = None
    rows = []
    for row in sequence["frames"]:
        found = find_image(images, row["image"])
        K = cameras.get(found[0]) if found else None
        T_camera_from_world = found[1] if K is not None else None
        if K_out is None and K is not None:
            K_out = K

        x = None
        if T_camera_from_world is not None and row.get("mask_valid", True) and row.get("mask"):
            mask_path = run / row["mask"]
            if mask_path.is_file():
                x = estimate_box_x(read_mask(mask_path), K, T_camera_from_world, box_size)

        rows.append({
            "frame_id": row["frame_id"],
            "camera_valid": T_camera_from_world is not None,
            "object_valid": x is not None,
            "T_camera_from_world": matrix(T_camera_from_world) if T_camera_from_world is not None else None,
            "T_world_from_object": matrix(box_pose(x, box_z)) if x is not None else None,
            "camera_source": CAMERA_SOURCE,
            "object_source": OBJECT_SOURCE if x is not None else None,
        })

    if K_out is None:
        raise ValueError("No sequence image matches a camera in images.txt")
    return {"K": matrix(K_out), "box_size_m": box_size, "frames": rows}


def simulate_ball(motion, scene):
    """Kinematic push on the table plane: the box's +X face carries the ball along."""
    radius = float(scene["ball"]["radius_m"])
    center = np.array(scene["ball"]["initial_center_world_m"], dtype=float)
    half = np.array(motion["box_size_m"], dtype=float) / 2.0

    rows = []
    previous_front = None
    for index, row in enumerate(motion["frames"]):
        contact = False
        if row["object_valid"]:
            box_center = np.array(row["T_world_from_object"], dtype=float)[:3, 3]
            front = box_center[0] + half[0]
            advancing = previous_front is not None and front > previous_front
            reaches = front >= center[0] - radius and box_center[0] - half[0] < center[0] + radius
            beside = abs(center[1] - box_center[1]) < half[1] + radius
            below_top = center[2] - radius < box_center[2] + half[2]
            if index > 0 and advancing and reaches and beside and below_top:
                center[0] = front + radius
                contact = True
            previous_front = front
        rows.append({
            "frame_id": row["frame_id"],
            "valid": True,
            "ball_center_world_m": [round(float(v), 9) + 0.0 for v in center],
            "contact": contact,
        })
    return {"ball_radius_m": radius, "frames": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", required=True, type=Path, help="run directory with sequence.json and masks")
    parser.add_argument("--scene", required=True, type=Path, help="scene settings JSON")
    args = parser.parse_args()

    run = args.run.resolve()
    scene = load_json(args.scene)
    motion = estimate_motion(run, scene)
    simulation = simulate_ball(motion, scene)
    write_json(run / "motion.json", motion)
    write_json(run / "simulation.json", simulation)

    for pose, ball in zip(motion["frames"], simulation["frames"]):
        x = pose["T_world_from_object"][0][3] if pose["object_valid"] else None
        print(f"frame {pose['frame_id']}: box_x={x} ball_x={ball['ball_center_world_m'][0]:.3f} "
              f"contact={ball['contact']}")


if __name__ == "__main__":
    main()
