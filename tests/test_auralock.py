import contextlib
import importlib.util
import io
import os
import shutil
import struct
import subprocess
import tempfile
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


def load_presence():
    spec = importlib.util.spec_from_file_location("check_presence", ROOT / "bin/check-presence.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class PrivacyShutter(unittest.TestCase):
    def covered(self, value):
        presence = load_presence()

        def ioctl(fd, request, data):
            if isinstance(value, OSError):
                raise value
            return struct.pack("Ii", struct.unpack("Ii", data)[0], value)
        with mock.patch.object(presence.fcntl, "ioctl", ioctl):
            return presence.shutter_closed("/dev/null")

    def test_reads_the_shutter(self):
        self.assertTrue(self.covered(1))
        self.assertFalse(self.covered(0))

    def test_unknown_counts_as_open(self):
        self.assertFalse(self.covered(OSError("no such control")))
        self.assertFalse(load_presence().shutter_closed("/dev/does-not-exist"))

    def presence_after(self, closed_from=None, face_from=None):
        """Run the check on a camera at 10 fps. Returns its exit code and how long it ran."""
        presence = load_presence()
        clock = [0.0]
        camera = mock.Mock()

        def read():
            clock[0] += 0.1
            return True, mock.Mock(shape=(480, 640, 3))
        camera.read.side_effect = read
        seen = lambda start: start is not None and clock[0] >= start
        detector = mock.Mock()
        detector.detect.side_effect = lambda frame: (1, [1] if seen(face_from) else None)
        with mock.patch.object(presence, "shutter_closed", side_effect=lambda path: seen(closed_from)), \
             mock.patch.object(presence.time, "monotonic", side_effect=lambda: clock[0]), \
             mock.patch.object(presence.os.path, "exists", return_value=True), \
             mock.patch.object(presence.cv2, "FaceDetectorYN", mock.Mock(create=lambda **kw: detector)), \
             mock.patch.object(presence.cv2, "VideoCapture", return_value=camera):
            code = presence.main()
        camera.release.assert_called_once()
        return code, clock[0]

    def test_waits_for_a_late_shutter_signal(self):
        # The IdeaPad Pro 5 reports a closed shutter 0.85 s after it starts streaming.
        self.assertEqual(self.presence_after(closed_from=0.85)[0], load_presence().SHUTTER_CLOSED)

    def test_a_face_ends_the_check_early(self):
        code, seconds = self.presence_after(face_from=0)
        self.assertEqual(code, 0)
        self.assertLess(seconds, 0.7)

    def test_nobody_there(self):
        code, seconds = self.presence_after()
        self.assertEqual(code, 1)
        self.assertLess(seconds, 2)


class WalkAway(unittest.TestCase):
    def locks_when_presence_exits(self, code):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            shutil.copy(ROOT / "bin/walkaway-handler.sh", tmp)
            log = tmp / "log"
            stubs = {name: f'echo "{name} $*" >> "{log}"' for name in ("loginctl", "kscreen-doctor", "gdbus", "qdbus6", "sleep")}
            stubs["check-presence.py"] = f"exit {code}"
            for name, body in stubs.items():
                (tmp / name).write_text(f"#!/bin/sh\n{body}\n")
                (tmp / name).chmod(0o755)
            subprocess.run(["bash", str(tmp / "walkaway-handler.sh")], check=False,
                           env={**os.environ, "PATH": f"{tmp}:{os.environ['PATH']}"})
            return "loginctl lock-session" in log.read_text()

    def test_locks_only_when_you_are_gone(self):
        self.assertFalse(self.locks_when_presence_exits(0))
        self.assertTrue(self.locks_when_presence_exits(1))

    def test_closed_shutter_does_not_lock(self):
        self.assertFalse(self.locks_when_presence_exits(load_presence().SHUTTER_CLOSED))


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
