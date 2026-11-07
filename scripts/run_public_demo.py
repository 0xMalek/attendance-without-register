"""Reproducible ORL enrollment and evaluation at a fixed recognition threshold.

No camera, network, synthetic images or test-set threshold tuning are used here.
Run from any directory: python path/to/scripts/run_public_demo.py
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import sys
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from attendance.storage import AttendanceLog, Gallery
from attendance.vision import FaceEngine


def read_manifest(root: Path) -> list[dict]:
    with (root / 'manifest.csv').open(newline='', encoding='utf-8-sig') as stream:
        rows = list(csv.DictReader(stream))
    seen = set()
    valid = {'enrollment', 'validation', 'test', 'unknown_validation', 'unknown_test'}
    for row in rows:
        if row['path'] in seen or row['split'] not in valid:
            raise ValueError('Manifest contains a duplicate path or invalid split.')
        path = (root / row['path']).resolve()
        if not path.is_relative_to(root.resolve()) or not path.is_file():
            raise ValueError(f'Invalid or missing image: {row["path"]}')
        seen.add(row['path'])
    enrolled = {row['student_id'] for row in rows if row['split'] == 'enrollment'}
    unknown_val = {row['student_id'] for row in rows if row['split'] == 'unknown_validation'}
    unknown_test = {row['student_id'] for row in rows if row['split'] == 'unknown_test'}
    if enrolled & (unknown_val | unknown_test) or unknown_val & unknown_test:
        raise ValueError('Enrolled and unknown identity groups must be disjoint.')
    return rows


def apply_threshold(row: dict, threshold: float) -> str | None:
    return row['best_id'] if row['score'] is not None and row['score'] >= threshold else None


def summarize(rows: list[dict], threshold: float) -> dict:
    known = [row for row in rows if row['split'] in {'validation', 'test'}]
    unknown = [row for row in rows if row['split'].startswith('unknown_')]
    correct = sum(apply_threshold(row, threshold) == row['student_id'] for row in known)
    wrong = sum(apply_threshold(row, threshold) not in {None, row['student_id']} for row in known)
    unknown_accepted = sum(apply_threshold(row, threshold) is not None for row in unknown)
    return {
        'threshold': round(float(threshold), 6),
        'known_total': len(known), 'known_correct': correct,
        'known_wrong_identity': wrong,
        'known_rejected': len(known) - correct - wrong,
        'known_identification_rate': correct / len(known) if known else None,
        'unknown_total': len(unknown), 'unknown_false_accepts': unknown_accepted,
        'unknown_rejected': len(unknown) - unknown_accepted,
        'unknown_false_accept_rate': unknown_accepted / len(unknown) if unknown else None,
        'face_status_counts': dict(Counter(row['face_status'] for row in rows)),
        'unknown_detection_failures': sum(row['face_status'] != 'recognized' for row in unknown),
    }


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset', type=Path, default=ROOT / 'data/public_samples')
    parser.add_argument('--models', type=Path, default=ROOT / 'models')
    parser.add_argument('--output', type=Path, default=ROOT / 'output/demo')
    parser.add_argument('--threshold', type=float, default=0.363,
                        help='Fixed cosine threshold; default is the OpenCV tutorial baseline.')
    args = parser.parse_args()
    if not np.isfinite(args.threshold) or not -1 <= args.threshold <= 1:
        parser.error('--threshold must be finite and in [-1, 1].')
    args.output.mkdir(parents=True, exist_ok=True)
    manifest = read_manifest(args.dataset)
    engine = FaceEngine(args.models)
    # Always build a fresh gallery; public templates never enter the private gallery.
    gallery = Gallery(args.output / 'gallery.json')
    gallery.entries = {}
    images_by_id: dict[str, list] = {}
    names = {}
    enrollment_errors = []
    for row in manifest:
        if row['split'] != 'enrollment':
            continue
        image = cv2.imread(str(args.dataset / row['path']))
        try:
            embedding = engine.embedding(image)
            images_by_id.setdefault(row['student_id'], []).append(embedding)
            names[row['student_id']] = row['name']
        except ValueError as exc:
            enrollment_errors.append({'path': row['path'], 'reason': str(exc)})
    for student_id, vectors in images_by_id.items():
        gallery.enroll(student_id, names[student_id], vectors)
    expected_ids = {row['student_id'] for row in manifest if row['split'] == 'enrollment'}
    if set(gallery.entries) != expected_ids:
        raise ValueError('Some enrolled identities have no detectable face images. See image quality.')
    gallery.save()
    print(f'Enrolled {len(gallery.entries)} public identities; '
          f'{sum(map(len, images_by_id.values()))} valid enrollment images.', flush=True)

    scored = []
    for row in manifest:
        if row['split'] == 'enrollment':
            continue
        image = cv2.imread(str(args.dataset / row['path']))
        started = time.perf_counter()
        result = engine.recognize(image, gallery, threshold=-1.0)
        duration = time.perf_counter() - started
        scored.append({**row, 'best_id': result['student_id'], 'score': result['score'],
                       'face_status': result['status'], 'seconds': duration})
    validation = [row for row in scored if row['split'] in {'validation', 'unknown_validation'}]
    test = [row for row in scored if row['split'] in {'test', 'unknown_test'}]
    threshold = args.threshold
    test_metrics = summarize(test, threshold)
    for row in scored:
        row['predicted_id'] = apply_threshold(row, threshold) or 'Unknown'
        row['decision_correct'] = (row['predicted_id'] == row['student_id'] if row['split'] in {'test', 'validation'}
                                   else row['predicted_id'] == 'Unknown')
    write_csv(args.output / 'predictions.csv', scored,
              ['path', 'student_id', 'name', 'split', 'best_id', 'score', 'face_status',
               'predicted_id', 'decision_correct', 'seconds'])

    # Separate fixed-session replay: this is an image-based integration demo,
    # not evidence of webcam frame stability or real classroom attendance.
    attendance = args.output / 'attendance.csv'
    if attendance.exists():
        attendance.unlink()  # This script owns only its reproducible demo output.
    log = AttendanceLog(attendance)
    repeated_suppressed = 0
    attempts = 0
    for row in test:
        sid = apply_threshold(row, threshold)
        if sid is None:
            continue
        attempts += 1
        record = gallery.get(sid)
        log.record(sid, record['name'], 'PUBLIC_DEMO', row['score'])
        if not AttendanceLog(attendance).record(sid, record['name'], 'PUBLIC_DEMO', row['score']):
            repeated_suppressed += 1
    logging_metrics = {'recognized_image_attempts': attempts, 'unique_csv_records': len(log.rows()),
                       'deliberate_repeat_attempts': attempts,
                       'deliberate_repeats_suppressed': repeated_suppressed}

    # A contact sheet of held-out samples gives a reviewable demo result.
    representative = {}
    for row in test:
        representative.setdefault(row['student_id'], row)
    tiles = []
    for row in representative.values():
        tile = np.full((190, 165, 3), 245, dtype=np.uint8)
        image = cv2.imread(str(args.dataset / row['path']))
        resized = cv2.resize(image, (92, 112))
        tile[12:124, 36:128] = resized
        ok = row['decision_correct']
        color = (35, 110, 25) if ok else (25, 25, 200)
        expected = row['student_id'] if row['split'] == 'test' else 'Unknown'
        cv2.putText(tile, f'True: {expected}', (8, 143), cv2.FONT_HERSHEY_SIMPLEX, .38, (35, 35, 35), 1)
        cv2.putText(tile, f'Got: {row["predicted_id"]}', (8, 162), cv2.FONT_HERSHEY_SIMPLEX, .38, color, 1)
        cv2.putText(tile, 'HELD-OUT PUBLIC IMAGE', (8, 180), cv2.FONT_HERSHEY_SIMPLEX, .28, (90, 90, 90), 1)
        tiles.append(tile)
    while len(tiles) % 7:
        tiles.append(np.full((190, 165, 3), 245, dtype=np.uint8))
    sheet = np.vstack([np.hstack(tiles[i:i+7]) for i in range(0, len(tiles), 7)])
    cv2.imwrite(str(args.output / 'public_demo_contact_sheet.jpg'), sheet)

    durations = [row['seconds'] for row in scored]
    metrics = {
        'run_time': datetime.now().astimezone().isoformat(timespec='seconds'),
        'dataset': 'AT&T Database of Faces (ORL), full 400 original PGM images',
        'split_counts': dict(Counter(row['split'] for row in manifest)),
        'manifest_sha256': hashlib.sha256((args.dataset / 'manifest.csv').read_bytes()).hexdigest(),
        'enrolled_identities': len(gallery.entries),
        'valid_enrollment_images': sum(map(len, images_by_id.values())),
        'enrollment_errors': enrollment_errors,
        'threshold_policy': 'Fixed OpenCV tutorial baseline 0.363 by default, shared with the CLI. '
                            'No threshold selected using the final test set.',
        'selected_threshold': threshold,
        'validation': summarize(validation, threshold),
        'test': test_metrics,
        'logging_replay': logging_metrics,
        'processing': {'images_measured': len(durations), 'mean_ms': 1000 * float(np.mean(durations)),
                       'median_ms': 1000 * float(np.median(durations)),
                       'note': 'CPU detect+align+embed+gallery match per still image; not live webcam FPS.'},
        'environment': {'python': platform.python_version(), 'opencv': cv2.__version__,
                        'numpy': np.__version__, 'platform': platform.platform(),
                        'cpu': platform.processor()},
        'limitations': ['Historical, tightly cropped grayscale faces; not a classroom validation.',
                        'No live webcam or human volunteer session was run by the assistant.',
                        'No liveness or anti-spoofing component.',
                        'Threshold must be revalidated for new identities and camera conditions.'],
    }
    (args.output / 'metrics.json').write_text(json.dumps(metrics, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'threshold': threshold, 'test': test_metrics, 'logging': logging_metrics,
                      'mean_ms': metrics['processing']['mean_ms']}, indent=2))
    print(f'Outputs: {args.output}')
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, ValueError, cv2.error) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        raise SystemExit(1)
