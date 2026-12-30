"""The desk starts its agent again when the agent's supervisor dies, and stops it properly when the desk stops.

The real script runs under /bin/sh with a fake `uremot`, `sleep` and `date` first on its PATH.
"""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest

ROOTFS = Path(__file__).resolve().parents[1] / "images/base/rootfs"
HOOK = ROOTFS / "usr/local/bin/uremot-agent"
RESOLVER = ROOTFS / "usr/local/lib/uremot/runtime"

# Each `uremot agent start` takes the next run from runs.json: its exit code, the seconds it
# moves the fake clock, or "hang" to wait for a signal. `--help` answers as FAKE_HELP says.
FAKE_UREMOT = f"""#!{sys.executable}
import json, os, pathlib, signal, sys, time
d = pathlib.Path(os.environ['FAKE_DIR'])
if sys.argv[1:] == ['agent', 'start', '--help']:
    sys.exit(int(os.environ.get('FAKE_HELP', '0')))
if sys.argv[1:] == ['--version']:
    print('uremot 0.0.0'); sys.exit(0)
runs = json.loads((d / 'runs.json').read_text())
run = runs.pop(0)
(d / 'runs.json').write_text(json.dumps(runs))
with open(d / 'starts', 'a') as f:
    f.write('start\\n')
if run == 'hang':
    def term(*_):
        with open(d / 'signals', 'a') as f:
            f.write('TERM\\n')
        # The wrapper must remain alive while its child settles the terminal.
        time.sleep(0.2)
        (d / 'parent').write_text(str(os.getppid()))
        sys.exit(143)
    signal.signal(signal.SIGTERM, term)
    (d / 'hanging').write_text(str(os.getpid()))
    time.sleep(60)
    sys.exit(0)
clock = d / 'clock'
clock.write_text(str(int(clock.read_text()) + run.get('secs', 0)))
sys.exit(run['code'])
"""

FAKE_SLEEP = f"""#!{sys.executable}
import os, pathlib, sys, time
d = pathlib.Path(os.environ['FAKE_DIR'])
with open(d / 'sleeps', 'a') as f:
    f.write(sys.argv[1] + '\\n')
if os.environ.get('FAKE_SLEEP_REAL'):
    (d / 'sleeping').write_text(str(os.getpid()))
    time.sleep(60)
"""

FAKE_DATE = f"""#!{sys.executable}
import os, pathlib
print((pathlib.Path(os.environ['FAKE_DIR']) / 'clock').read_text())
"""


class HookTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        bin_dir = self.dir / "bin"
        bin_dir.mkdir()
        programs = self.dir / "programs"
        selected = programs / "1.3.45/bin"
        selected.mkdir(parents=True)
        (programs / "selected").write_text("1.3.45\n")
        for path, text in ((selected / "uremot", FAKE_UREMOT), (selected / "uremot-webrtc", ""),
                           (bin_dir / "sleep", FAKE_SLEEP), (bin_dir / "date", FAKE_DATE)):
            path.write_text(text)
            path.chmod(0o755)
        # the hook and its resolver as the base installs them, their fixed paths in this directory
        self.resolver = self.dir / "runtime"
        self.resolver.write_text(RESOLVER.read_text().replace("/usr/local/lib/uremot/programs", str(programs)))
        self.resolver.chmod(0o755)
        self.hook_path = self.dir / "uremot-agent"
        self.hook_path.write_text(HOOK.read_text().replace("/usr/local/lib/uremot/runtime", str(self.resolver)))
        (self.dir / "clock").write_text("1000")
        self.env = {
            "PATH": f"{bin_dir}:/usr/bin:/bin",
            "FAKE_DIR": str(self.dir),
        }

    def tearDown(self):
        self.tmp.cleanup()

    def hook(self, runs, **env):
        (self.dir / "runs.json").write_text(json.dumps(runs))
        return subprocess.Popen(
            ["/bin/sh", str(self.hook_path)],
            env={**self.env, **env},
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )

    def run_hook(self, runs, **env):
        process = self.hook(runs, **env)
        output, _ = process.communicate(timeout=20)
        return process.returncode, output

    def read(self, name):
        path = self.dir / name
        return path.read_text().split() if path.exists() else []

    def wait_for(self, name):
        deadline = time.monotonic() + 10
        while not (self.dir / name).exists():
            self.assertLess(time.monotonic(), deadline, f"no {name}")
            time.sleep(0.05)

    def test_no_agent_and_a_refused_start_end_the_hook(self):
        for code in (0, 3):
            with self.subTest(code=code):
                (self.dir / "starts").unlink(missing_ok=True)
                returncode, _ = self.run_hook([{"code": code}])
                self.assertEqual(returncode, code)
                self.assertEqual(len(self.read("starts")), 1)
                self.assertEqual(self.read("sleeps"), [])

    def test_a_uremot_without_agent_start_starts_nothing(self):
        returncode, output = self.run_hook([], FAKE_HELP="2")
        self.assertEqual(returncode, 0)
        self.assertIn("nothing to start", output)
        self.assertEqual(self.read("starts"), [])

    def test_a_supervisor_that_died_is_started_again_with_a_doubling_wait(self):
        # an abort (panic = "abort"), a SIGKILL (the OOM killer), an error, then a stop
        returncode, output = self.run_hook([{"code": 134}, {"code": 137}, {"code": 1}, {"code": 0}])
        self.assertEqual(returncode, 0)
        self.assertEqual(len(self.read("starts")), 4)
        self.assertEqual(self.read("sleeps"), ["2", "4", "8"])
        self.assertIn("agent start exited 137; starting it again in 4s", output)

    def test_the_wait_stops_growing_at_five_minutes(self):
        returncode, _ = self.run_hook([{"code": 134}] * 10 + [{"code": 3}])
        self.assertEqual(returncode, 3)
        self.assertEqual(
            self.read("sleeps"), ["2", "4", "8", "16", "32", "64", "128", "256", "300", "300"]
        )

    def test_a_run_of_ten_minutes_starts_the_wait_again_at_two_seconds(self):
        runs = [{"code": 134}, {"code": 134}, {"code": 134, "secs": 600}, {"code": 134, "secs": 599}]
        returncode, _ = self.run_hook(runs + [{"code": 0}])
        self.assertEqual(returncode, 0)
        self.assertEqual(self.read("sleeps"), ["2", "4", "2", "4"])

    def test_a_re_keyed_desk_restarts_at_the_base_wait_however_often_it_wakes(self):
        # every wake from memory re-keys the desk and the supervisor exits 4. The run
        # between wakes is short on the desk's clock, so a re-key read as a failure doubled the
        # wait to 5 min by the ninth wake. A crash after the re-keys starts from 2 s too.
        returncode, output = self.run_hook([{"code": 4}] * 10 + [{"code": 134}, {"code": 0}])
        self.assertEqual(returncode, 0)
        self.assertEqual(self.read("sleeps"), ["2"] * 11)
        self.assertIn("the desk was re-keyed; starting the agent again in 2s", output)

    def test_supervisord_stopping_the_hook_stops_the_start_and_restarts_nothing(self):
        process = self.hook(["hang", {"code": 0}])
        self.wait_for("hanging")
        process.send_signal(signal.SIGTERM)
        process.communicate(timeout=10)
        self.assertEqual(process.returncode, 143)
        self.assertEqual(self.read("signals"), ["TERM"])
        self.assertEqual(self.read("parent"), [str(process.pid)])
        self.assertEqual(len(self.read("starts")), 1)

    def test_supervisord_stopping_the_hook_during_its_wait_ends_it_at_once(self):
        process = self.hook([{"code": 134}, {"code": 0}], FAKE_SLEEP_REAL="1")
        self.wait_for("sleeping")
        sleeper = int((self.dir / "sleeping").read_text())
        started = time.monotonic()
        process.send_signal(signal.SIGTERM)
        process.communicate(timeout=10)
        self.assertLess(time.monotonic() - started, 5)
        self.assertEqual(process.returncode, 143)
        self.assertEqual(len(self.read("starts")), 1)
        self.assertTrue(gone(sleeper), "the wait outlived the hook")


def gone(pid):
    """The process ended within 2 s: absent, or a zombie its new parent has not reaped yet."""
    deadline = time.monotonic() + 2
    while time.monotonic() < deadline:
        try:
            state = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0]
        except (FileNotFoundError, ProcessLookupError):
            return True
        if state == "Z":
            return True
        time.sleep(0.05)
    return False


if __name__ == "__main__":
    unittest.main()
