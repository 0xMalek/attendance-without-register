"""External LFW checks for the fixed YuNet/SFace pipeline, separate from ORL.

Run python scripts/evaluate_lfw.py after the public ORL demo. Only anonymous
indices, decisions and aggregate counts are written to output/lfw.
"""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import sys
import tarfile
import threading
import time
from urllib.request import urlopen, Request

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from attendance.storage import Gallery
from attendance.vision import FaceEngine

THRESHOLD = 0.363
# scikit-learn's LFW mirrors and pinned SHA-256 digests.
SOURCES = {
    "lfw-funneled.tgz": ("5976015", "b47c8422c8cded889dc5a13418c4bc2abbda121092b3533a83306f90d900100a"),
    "pairs.txt": ("5976006", "ea42330c62c92989f9d7c03237ed5d591365e89b3e649747777b70e692dc1592"),
}


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def verified_file(cache, name):
    file_id, expected = SOURCES[name]
    cache.mkdir(parents=True, exist_ok=True)
    dest = cache / name
    if dest.is_file():
        if sha256(dest) != expected:
            raise ValueError(f"Different file at {dest}. Use an empty --cache folder.")
        return dest
    temp = dest.with_suffix(dest.suffix + ".part")
    for attempt, base in enumerate(["https://ndownloader.figshare.com/files/",
                                    "https://figshare.com/ndownloader/files/",
                                    "https://ndownloader.figshare.com/files/"]):
        try:
            print(f"Downloading {name} ...", flush=True)
            request = Request(base + file_id, headers={"User-Agent": "Python academic image evaluation"})
            with urlopen(request, timeout=180) as response, temp.open("wb") as out:
                for block in iter(lambda: response.read(1024 * 1024), b""):
                    out.write(block)
            if sha256(temp) != expected:
                raise ValueError(f"SHA-256 mismatch: {name}")
            temp.replace(dest)
            return dest
        except (OSError, ValueError) as exc:
            temp.unlink(missing_ok=True)
            if attempt == 2:
                raise RuntimeError(f"Could not verify {name}. See the LFW setup instructions.") from exc
            time.sleep(2 ** attempt)


def parse_pairs(path):
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    if lines[0].split() != ["10", "300"]:
        raise ValueError("Expected LFW's 10 folds with 300 pairs of each type per fold.")
    pairs = []
    def key(person, number):
        return f"{person}/{person}_{int(number):04d}.jpg"
    for line in lines[1:]:
        if not line.strip():
            continue
        fields = line.split()
        if len(fields) == 3:
            a, i, j = fields
            b = a
        elif len(fields) == 4:
            a, i, b, j = fields
            if a == b:
                raise ValueError("Invalid different-person pair.")
        else:
            raise ValueError("Unexpected pair file format.")
        pairs.append((key(a, i), key(b, j), a == b))
    if len(pairs) != 6000 or any(sum(s for _, _, s in pairs[i:i+600]) != 300 for i in range(0, 6000, 600)):
        raise ValueError("Unexpected pair count or fold balance.")
    return pairs


def read_images(archive):
    # Read members in memory. Never extract paths from the downloaded tar.
    images = {}
    with tarfile.open(archive, "r|gz") as source:
        for member in source:
            if not member.isfile() or not member.name.lower().endswith(".jpg"):
                continue
            path = PurePosixPath(member.name)
            name = "/".join(path.parts[-2:])
            if name in images or not path.name.startswith(path.parent.name + "_"):
                raise ValueError("Unexpected LFW file layout.")
            images[name] = source.extractfile(member).read()
    if len(images) != 13233 or len({s.split("/")[0] for s in images}) != 5749:
        raise ValueError("Expected 13,233 LFW images of 5,749 people.")
    return images


def extract(images, workers):
    cv2.setNumThreads(1)
    local = threading.local()
    def process(name):
        if not hasattr(local, "engine"):
            local.engine = FaceEngine(ROOT / "models")
        im = cv2.imdecode(np.frombuffer(images[name], dtype=np.uint8), cv2.IMREAD_COLOR)
        if im is None:
            raise ValueError("Cannot decode a public image.")
        try:
            return "ok", local.engine.embedding(im)
        except ValueError as exc:
            if str(exc).startswith("No face detected"):
                return "no_face", None
            if str(exc).startswith("Multiple faces detected"):
                return "multiple_faces", None
            raise
    keys = sorted(images)
    results = {}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for i, (key, value) in enumerate(zip(keys, pool.map(process, keys)), 1):
            results[key] = value
            if i % 2000 == 0 or i == len(keys):
                print(f"Processed {i:,} of {len(keys):,} public images.", flush=True)
    return results


def pair_counts(rows):
    counts = Counter(r["outcome"] for r in rows)
    tp, tn, fp, fn = [counts[k] for k in ["TP", "TN", "FP", "FN"]]
    scored = tp + tn + fp + fn
    return dict(total=len(rows), scored=scored, unavailable=len(rows)-scored,
                true_matches=tp, true_nonmatches=tn, false_matches=fp, false_nonmatches=fn,
                unavailable_same=counts["unavailable_same"], unavailable_different=counts["unavailable_different"],
                coverage=scored / len(rows), accuracy_scored=(tp + tn) / scored if scored else None,
                correct_fraction_all=(tp + tn) / len(rows),
                false_match_rate_scored=fp / (tn + fp) if tn + fp else None,
                false_nonmatch_rate_scored=fn / (tp + fn) if tp + fn else None)


def verify_pairs(pairs, vectors):
    rows = []
    for n, (a, b, same) in enumerate(pairs):
        status_a, x = vectors[a]
        status_b, y = vectors[b]
        score = None
        if x is None or y is None:
            outcome = "unavailable_same" if same else "unavailable_different"
        else:
            score = float(np.clip(np.dot(x, y), -1, 1))
            if score >= THRESHOLD:
                outcome = "TP" if same else "FP"
            else:
                outcome = "FN" if same else "TN"
        rows.append(dict(pair=n + 1, fold=1 + n // 600, same_person=int(same),
                         left=status_a, right=status_b, cosine=score, outcome=outcome))
    return rows


def test_gallery(vectors, gallery_path):
    # Independent external probes: exactly one per LFW identity, with no retries.
    gallery = Gallery(gallery_path)
    if set(gallery.entries) != {f"public_s{i:02d}" for i in range(1,31)}:
        raise ValueError("Use the 30-person public ORL demo gallery. Run scripts/run_public_demo.py first.")
    templates = []
    for entry in gallery.entries.values():
        v = np.asarray(entry["embedding"], dtype=np.float32)
        templates.append(v / np.linalg.norm(v))
    keys = [key for key in sorted(vectors) if key.endswith("_0001.jpg")]
    if len(keys) != 5749:
        raise ValueError("Expected one first image per LFW identity.")
    rows = []
    for index, key in enumerate(keys, 1):
        status, vector = vectors[key]
        score = None
        outcome = "unavailable"
        if vector is not None:
            score = float(np.clip(max(np.dot(vector, v) for v in templates), -1, 1))
            outcome = "accepted" if score >= THRESHOLD else "rejected"
        rows.append(dict(probe=index, detection=status, best_cosine=score, outcome=outcome))
    counts = Counter(r["outcome"] for r in rows)
    n = len(rows)
    scored = n - counts["unavailable"]
    return rows, dict(total=n, scored=scored, unavailable=counts["unavailable"],
                      accepted=counts["accepted"], rejected=counts["rejected"],
                      coverage=scored / n, acceptance_per_attempt=counts["accepted"] / n,
                      acceptance_scored=counts["accepted"] / scored if scored else None,
                      detection=dict(Counter(r["detection"] for r in rows)))


def write_csv(dest, rows):
    with dest.open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def run(cache, output, workers):
    pair_path = verified_file(cache, "pairs.txt")
    archive = verified_file(cache, "lfw-funneled.tgz")
    pairs = parse_pairs(pair_path)
    images = read_images(archive)
    vectors = extract(images, workers)
    pair_rows = verify_pairs(pairs, vectors)
    gallery = ROOT / "output/demo/gallery.json"
    probes, probe_counts = test_gallery(vectors, gallery)
    metrics = {
        "dataset": "Labeled Faces in the Wild (funneled)",
        "images": len(vectors), "identities": 5749,
        "detection": dict(Counter(s for s, _ in vectors.values())),
        "protocol": "Official pairs.txt pooled at a fixed threshold, without fold tuning. "
                    "Only images with one detected face can be scored. Non-scorable cases are separate.",
        "threshold": THRESHOLD, "detector_confidence": 0.8,
        "verification": pair_counts(pair_rows),
        "gallery_protocol": "First photo (_0001) per LFW identity against 30 enrolled ORL templates. "
                            "LFW identities are assumed unenrolled. Separate from the ORL test. "
                            "These images overlap the pairs experiment. No CSV attendance writes.",
        "gallery_sha256": sha256(gallery),
        "external_probes": probe_counts,
        "sources": {name: {"url": "https://ndownloader.figshare.com/files/" + file_id,
                            "sha256": h, "bytes": (cache/name).stat().st_size}
                    for name, (file_id, h) in SOURCES.items()},
        "environment": {"python": platform.python_version(), "opencv": cv2.__version__, "numpy": np.__version__},
    }
    folds = [dict(fold=i, **pair_counts([r for r in pair_rows if r["fold"] == i])) for i in range(1,11)]
    output.mkdir(parents=True, exist_ok=True)
    write_csv(output / "pair_decisions.csv", pair_rows)
    write_csv(output / "probe_decisions.csv", probes)
    write_csv(output / "fold_metrics.csv", folds)
    (output / "metrics.json").write_text(json.dumps(metrics, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=ROOT / "data/lfw_cache")
    parser.add_argument("--output", type=Path, default=ROOT / "output/lfw")
    parser.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1), choices=range(1, 9))
    args = parser.parse_args()
    run(args.cache, args.output, args.workers)
