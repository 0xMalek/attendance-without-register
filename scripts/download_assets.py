"""Download pinned upstream assets and prepare the official AT&T/ORL dataset.

Run from any directory: python scripts/download_assets.py
No pip dependencies are required. All paths stay within the project directory.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
COMMIT = "48b10fa505aeb51fbd127fc60a5c660040e823b7"
RAW = f"https://raw.githubusercontent.com/opencv/opencv_zoo/{COMMIT}"
MEDIA = f"https://media.githubusercontent.com/media/opencv/opencv_zoo/{COMMIT}"
AT_T = "https://www.cl.cam.ac.uk/research/dtg/attarchive/pub/data/att_faces.zip"

ASSETS = []
for folder, files in {
    "face_detection_yunet": ["demo.py", "yunet.py", "README.md", "LICENSE"],
    "face_recognition_sface": ["demo.py", "sface.py", "README.md", "LICENSE"],
}.items():
    for filename in files:
        ASSETS.append({"path": f"vendor/opencv_zoo/{folder}/{filename}",
                       "url": f"{RAW}/models/{folder}/{filename}"})
ASSETS += [
    {"path": "vendor/opencv_zoo/README.md", "url": f"{RAW}/README.md"},
    {"path": "models/face_detection_yunet_2023mar.onnx",
     "url": f"{MEDIA}/models/face_detection_yunet/face_detection_yunet_2023mar.onnx"},
    {"path": "models/face_recognition_sface_2021dec.onnx",
     "url": f"{MEDIA}/models/face_recognition_sface/face_recognition_sface_2021dec.onnx"},
    {"path": "data/public_samples/att_faces.zip", "url": AT_T},
    {"path": "data/public_samples/DATASET_SOURCE.html",
     "url": "https://www.cl.cam.ac.uk/research/dtg/attarchive/facedatabase.html"},
]


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def download(asset: dict, expected: dict | None, force: bool) -> dict:
    dest = ROOT / asset["path"]
    dest.parent.mkdir(parents=True, exist_ok=True)
    existing_ok = dest.is_file() and (
        expected is None or digest(dest) == expected["sha256"])
    if force or not existing_ok:
        print("Downloading", asset["path"], flush=True)
        request = urllib.request.Request(asset["url"], headers={
            "User-Agent": "AttendanceCoursework/1.0 public-research-assets"})
        temporary = dest.with_name(dest.name + ".part")
        try:
            with urllib.request.urlopen(request, timeout=90) as response, temporary.open("wb") as stream:
                while True:
                    block = response.read(1024 * 1024)
                    if not block:
                        break
                    stream.write(block)
            actual = digest(temporary)
            if expected is not None and actual != expected["sha256"]:
                raise ValueError(f"SHA-256 mismatch for {asset['path']}")
            temporary.replace(dest)
        finally:
            if temporary.exists():
                temporary.unlink()
    actual = digest(dest)
    if expected is not None and actual != expected["sha256"]:
        raise ValueError(f"SHA-256 mismatch for {asset['path']}")
    return {**asset, "sha256": actual, "bytes": dest.stat().st_size}


def prepare_dataset() -> dict:
    base = ROOT / "data" / "public_samples"
    archive = base / "att_faces.zip"
    pattern = re.compile(r"s([1-9]|[1-3][0-9]|40)/([1-9]|10)\.pgm")
    files = {}
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            match = pattern.fullmatch(name)
            if match:
                target = base / "orl" / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(z.read(name))
                files[(int(match[1]), int(match[2]))] = target
            elif name.upper() == "README":
                (base / "ORIGINAL_README.txt").write_bytes(z.read(name))
    if len(files) != 400:
        raise ValueError(f"Expected 400 labeled dataset files, found {len(files)}")
    rows = []
    counts = {}
    for (subject, image), path in sorted(files.items()):
        if subject <= 30:
            split = "enrollment" if image <= 5 else "validation" if image <= 7 else "test"
        else:
            split = "unknown_validation" if subject <= 35 else "unknown_test"
        counts[split] = counts.get(split, 0) + 1
        rows.append({"path": path.relative_to(base).as_posix(),
                     "student_id": f"public_s{subject:02d}",
                     "name": f"AT&T subject {subject:02d}",
                     "split": split, "enrolled": "true" if subject <= 30 else "false"})
    with (base / "manifest.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=["path", "student_id", "name", "split", "enrolled"])
        writer.writeheader()
        writer.writerows(rows)
    return {"name": "AT&T Database of Faces (formerly ORL)", "images": len(rows),
            "subjects": 40, "width": 92, "height": 112, "format": "PGM grayscale",
            "manifest": "data/public_samples/manifest.csv", "splits": counts,
            "protocol": "Team-defined deterministic split; not an official benchmark protocol."}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="Redownload assets, still verifying saved hashes")
    parser.add_argument("--refresh-manifest", action="store_true", help="Record fresh hashes; only for intentional asset updates")
    args = parser.parse_args()
    manifest_path = ROOT / "ASSET_SOURCES.json"
    previous = {}
    if manifest_path.exists() and not args.refresh_manifest:
        previous = {row["path"]: row for row in json.loads(manifest_path.read_text(encoding="utf-8"))["assets"]}
    assets = [download(asset, previous.get(asset["path"]), args.force) for asset in ASSETS]
    dataset = prepare_dataset()
    result = {"opencv_zoo_commit": COMMIT,
              "opencv_zoo_repository": "https://github.com/opencv/opencv_zoo",
              "dataset_source": "https://www.cl.cam.ac.uk/research/dtg/attarchive/facedatabase.html",
              "assets": assets, "dataset": dataset}
    manifest_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(dataset, indent=2))
    print("Verified", len(assets), "downloaded source/model assets")


if __name__ == "__main__":
    main()
