import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).with_name('launcher.py')
spec = importlib.util.spec_from_file_location('launcher', SOURCE)
launcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launcher)


class LauncherTests(unittest.TestCase):
    def test_rotation_retains_last_two_segments_and_private_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = launcher.SessionLog(Path(tmp), limit=8)
            log.write(b'abcdefghijklmnopqrst')
            log.close()
            self.assertEqual(log.path.read_bytes(), b'qrst')
            self.assertEqual(log.path.with_suffix('.log.1').read_bytes(), b'ijklmnop')
            self.assertEqual(log.path.stat().st_mode & 0o777, 0o600)

    def test_retention_removes_old_sessions(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(launcher.os, 'kill', side_effect=ProcessLookupError):
            for _ in range(launcher.KEEP + 2):
                log = launcher.SessionLog(Path(tmp), limit=2)
                log.write(b'abcd')
                log.close()
            self.assertEqual(len(list(Path(tmp).glob('*.log'))), launcher.KEEP)
            self.assertEqual(len(list(Path(tmp).glob('*.log.1'))), launcher.KEEP)

    def test_captures_stderr_and_preserves_exit_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run([sys.executable, str(SOURCE), sys.executable, '-c',
                                     'import sys; print("native failure",file=sys.stderr); sys.exit(7)'],
                                    env={**os.environ, 'XDG_STATE_HOME': tmp}, capture_output=True)
            self.assertEqual(result.returncode, 7)
            log = next(Path(tmp).rglob('*.log')).read_text()
            self.assertIn('native failure', log)
            self.assertIn('"returncode": 7', log)
            self.assertIn('"pid":', log)

    def test_write_failure_falls_back_without_losing_child_exit(self):
        with tempfile.TemporaryDirectory() as tmp:
            code = """
import importlib.util, sys
spec = importlib.util.spec_from_file_location('launcher', sys.argv[1])
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
class FullLog(m.SessionLog):
    def __init__(self, directory):
        super().__init__(directory)
        self.stream.close()
        self.stream = open('/dev/full', 'wb', buffering=0)
m.SessionLog = FullLog
sys.exit(m.main([sys.executable, '-c', 'import sys; print("after-full",file=sys.stderr); sys.exit(9)']))
"""
            result = subprocess.run([sys.executable, '-c', code, str(SOURCE)],
                                    env={**os.environ, 'XDG_STATE_HOME': tmp}, capture_output=True)
            self.assertEqual(result.returncode, 9)
            self.assertIn(b'after-full', result.stderr)

    def test_unavailable_directory_falls_back_to_stderr(self):
        with tempfile.NamedTemporaryFile() as tmp:
            result = subprocess.run([sys.executable, str(SOURCE), sys.executable, '-c',
                                     'import sys; print("fallback",file=sys.stderr)'],
                                    env={**os.environ, 'XDG_STATE_HOME': tmp.name}, capture_output=True)
            self.assertEqual(result.returncode, 0)
            self.assertIn(b'fallback', result.stderr)


if __name__ == '__main__':
    unittest.main()
