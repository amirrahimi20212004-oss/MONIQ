"""macOS-only camera and audio paths stay inert on Linux (e.g. Codespaces).

The live camera uses OpenCV's AVFoundation backend and the announcements use
the macOS `say` and `afplay` commands. Neither exists on Linux, and the runtime
already checks for them; these tests pin that behaviour so a Linux machine can
never open a camera or play audio by accident. On macOS the real devices are
deliberately not touched by the test suite, so the Linux-only cases skip there.
"""

from __future__ import annotations

import contextlib
import io
import shutil
import sys
import unittest
from unittest import mock

import second_sight
from second_sight import AudioAnnouncer, open_camera

LINUX = sys.platform.startswith("linux")


class AudioGuardTests(unittest.TestCase):
    def test_missing_say_and_afplay_disable_speech_and_cues(self) -> None:
        # Portable substitute for "this machine has no macOS audio commands".
        with mock.patch.object(second_sight.shutil, "which", return_value=None):
            announcer = AudioAnnouncer(autostart=False)
        try:
            self.assertFalse(announcer._can_speak)
            self.assertFalse(announcer._can_play_cues)
            self.assertEqual({}, announcer._cues)
        finally:
            announcer.stop()

    @unittest.skipUnless(LINUX, "checks the real Linux environment")
    def test_linux_has_no_macos_audio_commands(self) -> None:
        self.assertIsNone(shutil.which("say"))
        self.assertIsNone(shutil.which("afplay"))
        announcer = AudioAnnouncer(autostart=False)
        try:
            self.assertFalse(announcer._can_speak)
            self.assertFalse(announcer._can_play_cues)
        finally:
            announcer.stop()


class CameraGuardTests(unittest.TestCase):
    @unittest.skipUnless(LINUX, "on macOS this would open a real camera")
    def test_avfoundation_camera_cannot_open_on_linux(self) -> None:
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertIsNone(open_camera(0))
        self.assertIn("Cannot", out.getvalue())


if __name__ == "__main__":
    unittest.main()
