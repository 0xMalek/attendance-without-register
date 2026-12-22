"""Compare 1, 3 and 5 enrollment photos per identity using pretrained YuNet and SFace.

Run from the project root with python scripts/compare_templates.py.
The five-photo gallery is the original configuration. The smaller galleries
are controlled comparisons. No model weights or thresholds are fitted.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from attendance.storage import Gallery
from attendance.vision import FaceEngine
from scripts.run_public_demo import apply_threshold, read_manifest, summarize, write_csv

SHOTS = (1, 3, 5)
THRESHOLD = 0.363


def check_protocol(rows):
    """Catch a different split or swapped labels before comparing galleries."""
    expected = {}
    for person in range(1, 41):
        for number in range(1, 11):
            if person <= 30:
                split = 'enrollment' if number <= 5 else 'validation' if number <= 7 else 'test'
            else:
                split = 'unknown_validation' if person <= 35 else 'unknown_test'
            expected[f'orl/s{person}/{number}.pgm'] = (f'public_s{person:02d}', split)
    actual = {row['path']: (row['student_id'], row['split']) for row in rows}
    if actual != expected:
        raise ValueError('Expected the original 400-image AT&T/ORL manifest and splits.')


def evaluate(engine, dataset, queries, gallery, shots):
    for row in queries:
        image = cv2.imread(str(dataset / row['path']))
        # Save the nearest identity even when its score falls below the decision threshold.
        result = engine.recognize(image, gallery, threshold=-1.0)
        scored = dict(row, shots=shots, best_id=result['student_id'], score=result['score'],
                      face_status=result['status'])
        expected = 'Unknown' if row['split'].startswith('unknown_') else row['student_id']
        prediction = apply_threshold(scored, THRESHOLD) or 'Unknown'
        yield dict(scored, predicted_id=prediction, decision_correct=prediction == expected)


def metrics(scored, shots, split):
    rows = [r for r in scored if r['split'] in (split, 'unknown_' + split)]
    measures = summarize(rows, THRESHOLD)
    statuses = measures.pop('face_status_counts')
    measures['detection_failures'] = len(rows) - statuses.get('recognized', 0)
    measures['unknown_rejection_rate'] = measures['unknown_rejected'] / measures['unknown_total']
    correct = measures['known_correct'] + measures['unknown_rejected']
    measures['overall_accuracy'] = correct / len(rows)
    return {'shots': shots, 'split': split, **measures}


def compare(dataset, models, output):
    manifest = read_manifest(dataset)
    check_protocol(manifest)
    engine = FaceEngine(models)
    vectors, names, queries = {}, {}, []
    for row in sorted(manifest, key=lambda r: r['path']):
        if row['split'] != 'enrollment':
            queries.append(row)
            continue
        # Enrollment paths end in 1.pgm through 5.pgm, in that order per person.
        sid = row['student_id']
        names[sid] = row['name']
        image = cv2.imread(str(dataset / row['path']))
        vectors.setdefault(sid, []).append(engine.embedding(image))

    results, predictions = [], []
    with TemporaryDirectory() as temporary:
        for shots in SHOTS:
            gallery = Gallery(Path(temporary) / f'gallery_{shots}.json')
            for sid, embeddings in vectors.items():
                gallery.enroll(sid, names[sid], embeddings[:shots])
            scored = list(evaluate(engine, dataset, queries, gallery, shots))
            predictions.extend(scored)
            for split in ('validation', 'test'):
                m = metrics(scored, shots, split)
                results.append(m)
                print(f"{shots} photo(s) | {split:10} | known {m['known_correct']}/{m['known_total']}"
                      f" | unknown rejected {m['unknown_rejected']}/{m['unknown_total']}"
                      f" | false accepts {m['unknown_false_accepts']} | overall {m['overall_accuracy']:.2%}",
                      flush=True)

    report = {
        'dataset': 'AT&T Database of Faces (ORL)',
        'manifest_sha256': hashlib.sha256((dataset / 'manifest.csv').read_bytes()).hexdigest(),
        'detector': engine.DETECTOR_FILENAME,
        'recognizer': engine.RECOGNIZER_FILENAME,
        'software': {'python': platform.python_version(), 'opencv': cv2.__version__, 'numpy': np.__version__},
        'enrolled_identities': len(vectors),
        'protocol': 'First k enrollment images per subject. Normalized mean templates. Fixed cosine '
                    'threshold. Same validation and test queries for each k. No model training.',
        'final_shots': 5,
        'overall_accuracy': '(correct known identities + correct unknown rejections) / all queries',
        'results': results,
    }
    output.mkdir(parents=True, exist_ok=True)
    write_csv(output / 'metrics.csv', results, list(results[0]))
    write_csv(output / 'predictions.csv', predictions,
              ['shots', 'path', 'student_id', 'split', 'best_id', 'score', 'face_status',
               'predicted_id', 'decision_correct'])
    (output / 'metrics.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset', type=Path, default=ROOT / 'data/public_samples')
    parser.add_argument('--models', type=Path, default=ROOT / 'models')
    parser.add_argument('--output', type=Path, default=ROOT / 'output/comparison')
    args = parser.parse_args()
    compare(args.dataset, args.models, args.output)
