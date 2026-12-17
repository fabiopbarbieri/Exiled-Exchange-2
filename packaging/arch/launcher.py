#!/usr/bin/python3
"""Capture native stderr per execution; never require logging to launch the app."""
import datetime
import json
import os
from pathlib import Path
import signal
import subprocess
import sys

LIMIT = 2 * 1024 * 1024
KEEP = 10


class SessionLog:
    def __init__(self, directory, limit=LIMIT):
        self.limit = limit
        self.size = 0
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
        self.path = directory / f'{stamp}-{os.getpid()}.log'
        self.stream = self.path.open('xb', buffering=0)
        os.chmod(self.path, 0o600)
        # Timestamp names put newly started sessions last. Each session has two segments.
        for old in sorted(directory.glob('*.log'))[:-KEEP]:
            try:
                os.kill(int(old.stem.rsplit('-', 1)[1]), 0)
                continue  # Never prune a running launcher session.
            except ProcessLookupError:
                pass
            except (ValueError, PermissionError):
                continue
            old.unlink(missing_ok=True)
            old.with_suffix('.log.1').unlink(missing_ok=True)

    def write(self, data):
        while data:
            if self.size == self.limit:
                self.stream.close()
                self.path.replace(self.path.with_suffix('.log.1'))
                self.stream = self.path.open('wb', buffering=0)
                os.chmod(self.path, 0o600)
                self.size = 0
            part = data[:self.limit - self.size]
            written = self.stream.write(part)
            if not written:
                raise OSError("diagnostic log write made no progress")
            data = data[written:]
            self.size += written

    def close(self):
        self.stream.close()


def main(argv):
    if not argv:
        raise SystemExit('usage: launcher.py executable [arguments...]')
    os.umask(0o077)
    log = None
    try:
        state = Path(os.environ.get('XDG_STATE_HOME') or Path.home() / '.local/state')
        log = SessionLog(state / 'exiled-exchange-2-omarchy')
    except OSError as exc:
        print(f'Exiled diagnostic log unavailable: {exc.strerror}; using stderr', file=sys.stderr)
    if log is None:
        os.execv(argv[0], argv)
    try:
        child = subprocess.Popen(argv, stderr=subprocess.PIPE)
    except OSError:
        log.close()
        raise
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(sig, lambda signum, _frame: child.send_signal(signum))
    try:
        header = {'diagnostic': 'exiled-session-v1', 'pid': child.pid,
                  'time': datetime.datetime.now(datetime.timezone.utc).isoformat()}
        log.write((json.dumps(header) + '\n').encode())
    except OSError:
        log.close()
        log = None
    while True:
        data = os.read(child.stderr.fileno(), 8192)
        if not data:
            break
        if log is not None:
            try:
                log.write(data)
                continue
            except OSError:
                log.close()
                log = None
        try:
            os.write(2, data)
        except OSError:
            pass
    child.stderr.close()
    result = child.wait()
    if log is not None:
        try:
            log.write((json.dumps({'diagnostic': 'exiled-exit-v1', 'pid': child.pid,
                                  'returncode': result}) + '\n').encode())
        except OSError:
            pass
        log.close()
    return result if result >= 0 else 128 - result


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
