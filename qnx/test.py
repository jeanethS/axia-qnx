"""Pruebas de señal sintética. No evalúan la precisión en autos."""
import json
import struct
import subprocess
import unittest
from pathlib import Path

EXE = Path(__file__).parent / "dist/axia"


def trace(period=20, rpm=600, mode=1, peak=160, motion=False):
    audio = bytearray([6] * 1200)
    accel = bytearray([2 if motion else 255] * 1200)
    if period:
        for i in range(10, 1200, period):
            audio[i] = peak
            if motion:
                accel[i] = 30
    return struct.pack("<4sHBB", b"AX01", rpm, mode, 0) + audio + accel


def run(data):
    return json.loads(subprocess.check_output([EXE], input=data))


class TestAudio(unittest.TestCase):
    def test_rpm_and_motion(self):
        result = run(trace(motion=True))
        self.assertEqual(result["finding"], "engine_order")
        self.assertEqual(result["hz"], 10)
        self.assertEqual(result["motion_pct"], 100)
        self.assertIsNone(run(trace())["motion_pct"])

    def test_context_matters(self):
        self.assertEqual(run(trace(rpm=1450))["finding"], "periodic")
        self.assertEqual(run(trace(period=60, rpm=0, mode=2))["finding"], "turn_clicks")
        self.assertEqual(run(trace(period=60, rpm=0, mode=0))["finding"], "periodic")

    def test_unusable_and_steady(self):
        self.assertEqual(run(trace(peak=255))["finding"], "clipped")
        self.assertEqual(run(trace(peak=1).replace(bytes([6]), bytes([0])))["finding"], "quiet")
        self.assertEqual(run(trace(period=0))["finding"], "inconclusive")

    def test_soft_rhythm_under_background(self):
        frame = bytearray(trace())
        frame[8:1208] = bytes([80, 80, 110, 108] + [80] * 16) * 60
        result = run(frame)
        self.assertEqual(result["finding"], "modulation")
        self.assertEqual(result["hz"], 10)
        self.assertEqual(result["count"], 0)

    def test_short_recording(self):
        frame = bytearray(trace())
        frame[7] = 40
        self.assertEqual(run(frame)["count"], 40)
        frame[7] = 61
        self.assertNotEqual(subprocess.run([EXE], input=frame, capture_output=True).returncode, 0)

    def test_reject_bad_frames(self):
        frame = trace()
        for bad in [b"", frame[1:], frame + b"!", b"ZZ" + frame[2:], trace(rpm=65535), trace(mode=8)]:
            self.assertNotEqual(subprocess.run([EXE], input=bad, capture_output=True).returncode, 0)


if __name__ == "__main__":
    unittest.main()
