"""Run the automated checks without accessing a physical camera."""
from pathlib import Path
import io
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

if __name__ == '__main__':
    stream = io.StringIO()
    suite = unittest.defaultTestLoader.discover(str(ROOT / 'tests'))
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    output = stream.getvalue()
    print(output)
    destination = ROOT / 'output/demo'
    destination.mkdir(parents=True, exist_ok=True)
    (destination / 'test_results.txt').write_text(output, encoding='utf-8')
    (destination / 'test_summary.json').write_text(json.dumps({
        'tests_run': result.testsRun,
        'failures': len(result.failures), 'errors': len(result.errors),
        'skipped': len(result.skipped), 'success': result.wasSuccessful(),
        'physical_camera_used': False,
    }, indent=2) + '\n', encoding='utf-8')
    raise SystemExit(0 if result.wasSuccessful() else 1)
