import contextlib
import importlib.util
import io
import subprocess
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
UNITS = ["wake-watcher.service", "walkaway-idle.service"]


def load_watcher():
    spec = importlib.util.spec_from_file_location("wake_watcher", ROOT / "bin/wake-watcher.py")
    module = importlib.util.module_from_spec(spec)
    # Stops a watcher without a main() guard from looping forever on import.
    with mock.patch("time.sleep", side_effect=RuntimeError("loop ran on import")), \
         mock.patch("subprocess.run", side_effect=OSError):
        spec.loader.exec_module(module)
    return module


class WakeWatcher(unittest.TestCase):
    def test_failed_command_is_reported_and_the_rest_still_run(self):
        watcher = load_watcher()
        results = [
            subprocess.CompletedProcess([], 134, "", "could not connect to display"),
            subprocess.TimeoutExpired("qdbus6", 10),
            subprocess.CompletedProcess([], 0, "", ""),
        ]
        err = io.StringIO()
        with mock.patch.object(watcher.subprocess, "run", side_effect=results) as run, \
             contextlib.redirect_stderr(err):
            watcher.wake_display()
        self.assertEqual([c.args[0][0] for c in run.call_args_list],
                         ["kscreen-doctor", "qdbus6", "ydotool"])
        self.assertIn("could not connect to display", err.getvalue())
        self.assertIn("qdbus6", err.getvalue())


class Install(unittest.TestCase):
    def test_units_follow_the_graphical_session(self):
        for name in UNITS:
            lines = (ROOT / "systemd" / name).read_text().splitlines()
            for key in ("After", "PartOf", "WantedBy"):
                with self.subTest(unit=name, key=key):
                    self.assertIn(f"{key}=graphical-session.target", lines)

    def test_no_hardcoded_home(self):
        for path in [*ROOT.glob("bin/*.*"), *ROOT.glob("systemd/*"), ROOT / "install.sh"]:
            with self.subTest(path=path.name):
                self.assertNotIn("/home/", path.read_text())


if __name__ == "__main__":
    unittest.main()
