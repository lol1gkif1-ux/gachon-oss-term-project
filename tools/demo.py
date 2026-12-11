"""Run the four-frame demo, or check one module against shared inputs."""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "examples/contract"
SCENE = ROOT / "docs/scene.example.json"
MODULES = {
    "segment": "src.segment.extract",
    "pose": "src.pose.estimate",
    "physics": "src.physics.simulate",
    "composite": "src.composite.render",
}
INPUTS = {
    "segment": (),
    "pose": ("sequence.json", "frames", "masks"),
    "physics": ("sequence.json", "motion.json"),
    "composite": ("sequence.json", "frames", "masks", "motion.json", "simulation.json"),
}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def image(path):
    # imdecode also handles Windows paths containing Korean characters.
    pixels = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_UNCHANGED)
    check(pixels is not None, f"Cannot decode {path}")
    return pixels


def rows(document):
    frames = document["frames"]
    check([row["frame_id"] for row in frames] == list(range(4)), "Expected frame IDs 0..3")
    return frames


def seed(stage, out):
    for entry in INPUTS[stage]:
        src = FIXTURE / entry
        if src.is_dir():
            shutil.copytree(src, out / entry)
        else:
            shutil.copyfile(src, out / entry)


def run_module(stage, out, scene=SCENE):
    module = MODULES[stage]
    source = ROOT.joinpath(*module.split(".")).with_suffix(".py")
    check(source.is_file(), f"Missing implementation: {source.relative_to(ROOT).as_posix()}")
    args = [sys.executable, "-m", module, "--run", str(out), "--scene", str(scene)]
    if stage == "segment":
        args += ["--video", str(FIXTURE / "clip.avi"), "--bbox", "43", "18", "55", "64"]
    subprocess.run(args, cwd=ROOT, check=True)


def check_segment(out):
    seq = load(out / "sequence.json")
    check((seq["width"], seq["height"], seq["fps"], seq["frame_count"]) == (160, 120, 10, 4),
          "Expected 160x120, 10 fps, four frames")
    reference = rows(load(FIXTURE / "sequence.json"))
    for actual, golden in zip(rows(seq), reference):
        num = actual["frame_id"]
        check(actual["mask_valid"] and abs(actual["t_s"] - num / 10) < 1e-6, f"Frame {num} metadata")
        check(actual["image"] == golden["image"] and actual["mask"] == golden["mask"],
              f"Frame {num} paths must use the six-digit fixture convention")
        check(image(out / actual["image"]).shape == (120, 160, 3), f"Frame {num} image shape")
        mask = image(out / actual["mask"])
        target = image(FIXTURE / golden["mask"])
        check(mask.shape == target.shape and mask.dtype == np.uint8 and np.isin(mask, [0, 255]).all(),
              f"Frame {num} requires a binary 8-bit grayscale mask")
        iou = np.count_nonzero(mask & target) / np.count_nonzero(mask | target)
        check(iou >= 0.75, f"Frame {num} IoU {iou:.3f} < 0.75")


def check_pose(out):
    actual = load(out / "motion.json")
    expected = load(FIXTURE / "motion.json")
    for key in ("K", "box_size_m"):
        check(np.allclose(actual[key], expected[key], atol=1e-5), f"Wrong motion.{key}")
    previous_x = -np.inf
    for row, target in zip(rows(actual), rows(expected)):
        num = row["frame_id"]
        check(row["object_valid"] and row["camera_valid"], f"Frame {num} invalid pose")
        check(row["camera_source"] == "colmap_text_synthetic" and row["object_source"] == "mask_plane_x",
              f"Frame {num} pose provenance must identify COLMAP text and mask estimate")
        check(np.allclose(row["T_camera_from_world"], target["T_camera_from_world"], atol=1e-5),
              f"Frame {num} camera transform")
        pose = np.asarray(row["T_world_from_object"])
        target_pose = np.asarray(target["T_world_from_object"])
        check(pose.shape == (4, 4) and np.isfinite(pose).all(), f"Frame {num} object transform")
        x = pose[0, 3]
        check(previous_x < x and abs(x - target_pose[0, 3]) <= 0.05, f"Frame {num} box X: {x}")
        check(np.allclose(pose[1:], target_pose[1:], atol=1e-5) and
              np.allclose(pose[0, :3], target_pose[0, :3], atol=1e-5), f"Frame {num} box axes/height")
        previous_x = x


def check_physics(out):
    scene = load(SCENE)
    expected_start = list(scene["ball"]["initial_center_world_m"])
    hit = load(out / "simulation.json")
    hit_rows = rows(hit)
    centers = np.asarray([row["ball_center_world_m"] for row in hit_rows])
    check(all(row["valid"] for row in hit_rows) and np.isfinite(centers).all(), "Invalid ball track")
    check(np.isclose(hit["ball_radius_m"], scene["ball"]["radius_m"]), "Ball radius changed")
    check(np.allclose(centers[0], expected_start, atol=1e-5), "Ball initial position changed")
    check(any(row["contact"] is True for row in hit_rows) and centers[-1, 0] > centers[0, 0],
          "Moving box must contact and push the ball along +X")

    miss = out / "miss"
    miss.mkdir()
    for name in INPUTS["physics"]:
        shutil.copyfile(out / name, miss / name)
    scene["ball"]["initial_center_world_m"][1] = 0.7
    miss_scene = miss / "scene.json"
    miss_scene.write_text(json.dumps(scene), encoding="utf-8")
    run_module("physics", miss, miss_scene)
    for row in rows(load(miss / "simulation.json")):
        check(row["valid"] and row["contact"] is False and
              np.allclose(row["ball_center_world_m"][:2], [expected_start[0], 0.7], atol=1e-5),
              f"Miss control: unexpected lateral motion/contact at frame {row['frame_id']}")


def check_composite(out, golden_tracks):
    rendered = [image(out / "rendered" / f"{i:06}.png") for i in range(4)]
    check(all(frame.shape == (120, 160, 3) for frame in rendered), "Rendered PNG size/channels")
    sheet = image(out / "preview.png")
    montage = np.vstack((np.hstack(rendered[:2]), np.hstack(rendered[2:])))
    check(np.array_equal(sheet, montage), "preview.png must tile the four rendered frames in reading order")
    sequence = rows(load(out / "sequence.json"))
    source_frames = [image(out / row["image"]) for row in sequence]
    check(any(np.any(src != dst) for src, dst in zip(source_frames, rendered)), "No ball appears in any frame")
    if golden_tracks:
        for i, x in enumerate((69, 80, 91, 101)):
            changed = not np.array_equal(source_frames[i][46, x], rendered[i][46, x])
            check(changed == (i % 2 == 0), f"Incorrect sphere visibility at frame {i}, pixel ({x},46)")
    video = cv2.VideoCapture(str(out / "composite.avi"))
    try:
        check(video.isOpened() and abs(video.get(cv2.CAP_PROP_FPS) - 10) < 0.01, "AVI must open at 10 fps")
        for i in range(4):
            ok, frame = video.read()
            check(ok and frame.shape == (120, 160, 3), f"Missing or invalid AVI frame {i}")
        check(not video.read()[0], "AVI has extra frames")
    finally:
        video.release()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=[*MODULES, "all"])
    parser.add_argument("--out", required=True, type=Path, help="new or empty output directory")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    check(not any(out.iterdir()), f"Choose a new or empty output directory: {out}")
    integrated = args.stage == "all"
    if not integrated:
        seed(args.stage, out)
    validators = {"segment": check_segment, "pose": check_pose, "physics": check_physics}
    for stage in MODULES if integrated else [args.stage]:
        run_module(stage, out)
        if stage == "composite":
            check_composite(out, golden_tracks=not integrated)
        else:
            validators[stage](out)
        print(f"PASS {stage}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, FileNotFoundError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
