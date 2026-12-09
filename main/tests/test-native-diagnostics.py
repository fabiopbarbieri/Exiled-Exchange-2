"""Real N-API failure in an isolated child; no core dumps or input hooks."""
import ctypes
import json
import os
from pathlib import Path
import resource
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
NODE = Path(shutil.which('node')).resolve()


def no_core():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    if ctypes.CDLL(None).prctl(4, 0, 0, 0, 0) != 0:
        raise RuntimeError('cannot disable core dumps')


class NativeDiagnostics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='exiled-native-test-')
        cls.addon = Path(cls.tmp.name) / 'test.node'
        subprocess.run(['cc', '-shared', '-fPIC', '-pthread', '-Wall', '-Wextra',
                        '-I' + str(NODE.parent.parent / 'include/node'),
                        str(ROOT / 'tests/native-diagnostics.c'), '-o', str(cls.addon)], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_failure(self, detail_failure=False, stderr=subprocess.PIPE):
        env = dict(os.environ)
        if detail_failure:
            env['EXILED_TEST_DETAIL_FAILURE'] = '1'
        return subprocess.run([os.environ.get('EXILED_TEST_RUNTIME', str(NODE)), '-e', 'require(process.argv[1]).fail()', str(self.addon)],
                              env=env, stdout=subprocess.PIPE, stderr=stderr,
                              preexec_fn=no_core, timeout=10)

    def test_real_error_is_recorded_before_abort(self):
        result = self.run_failure()
        self.assertEqual(result.returncode, -6)
        line = result.stderr.splitlines()[0]
        record = json.loads(line)
        self.assertEqual(record['status_name'], 'napi_invalid_arg')
        self.assertEqual(record['status'], 1)
        self.assertEqual(record['detail_status'], 0)
        self.assertNotEqual(record['detail'], 'unavailable')
        self.assertTrue(record['worker_running'])
        self.assertEqual(record['event_category'], 'keyboard')
        self.assertGreater(record['pid'], 0)
        self.assertGreater(record['time_ms'], 0)
        self.assertNotIn('keycode', record)
        self.assertIn(b'FATAL ERROR: uiohook_to_js_event', result.stderr)

    def test_detail_lookup_failure_preserves_abort_and_status(self):
        result = self.run_failure(True)
        self.assertEqual(result.returncode, -6)
        record = json.loads(result.stderr.splitlines()[0])
        self.assertEqual(record['detail'], 'unavailable')
        self.assertEqual(record['status'], 1)
        self.assertNotEqual(record['detail_status'], 0)

    def test_unwritable_stderr_does_not_prevent_abort(self):
        with open('/dev/full', 'wb') as sink:
            result = self.run_failure(stderr=sink)
        self.assertEqual(result.returncode, -6)


if __name__ == '__main__':
    unittest.main()
