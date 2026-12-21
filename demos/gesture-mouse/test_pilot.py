"""Exercise the pilot's actual capture loop with a simulated camera, clock and UI."""

import csv
import io
from contextlib import ExitStack, redirect_stdout
from itertools import count
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

import tap_pilot as pilot


class PilotControlsTest(unittest.TestCase):
    def run_simulated(self, root, trigger, *, complete):
        frame = np.zeros((48, 64, 3), dtype=np.uint8)
        camera = SimpleNamespace(read=lambda: (True, frame.copy()))
        hand = [SimpleNamespace(x=0.25, y=0.5) for _ in range(21)]
        hand[17].x = 0.75
        drawn, headers = set(), []
        callback = None
        calls = 0

        def install_callback(name, function):
            nonlocal callback
            callback = function

        def draw(image, text, *args):
            drawn.add(text)
            if "Esc to quit" in text:
                headers.append(text.split("/")[0])
            return image

        def wait(delay):
            nonlocal calls
            calls += 1
            if calls > 1600:
                self.fail("Trial loop never finished")
            if calls == 3 and trigger == "click":
                callback(pilot.cv2.EVENT_LBUTTONDOWN, 0, 0, 0, None)
            if calls == 3 and trigger != "click":
                return trigger
            if not complete and headers[-1] == "2":
                return 27
            return -1

        with ExitStack() as stack:
            for name in ("namedWindow", "resizeWindow", "imshow"):
                stack.enter_context(patch.object(pilot.cv2, name, lambda *args: None))
            for name, func in (("setMouseCallback", install_callback), ("putText", draw),
                               ("getWindowProperty", lambda *a: 1), ("waitKey", wait)):
                stack.enter_context(patch.object(pilot.cv2, name, func))
            clock = count()
            stack.enter_context(patch.object(pilot, "monotonic", lambda: next(clock) * 0.1))
            stack.enter_context(patch.object(
                pilot, "landmarks", lambda *a: [hand] if headers and headers[-1] != "1" else []
            ))
            output = stack.enter_context(redirect_stdout(io.StringIO()))
            path = pilot.run_trial_loop(camera, None, 0, root)
        self.assertTrue(any("GET READY" in line for line in drawn))
        self.assertTrue(any("GO - do it once" in line for line in drawn))
        return path, output.getvalue()

    def test_one_click_finishes_all_trials_and_exports_missing_tracking(self):
        with TemporaryDirectory() as tmp:
            path, output = self.run_simulated(Path(tmp), "click", complete=True)
            with path.open() as stream:
                rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 24)
        self.assertEqual(rows[0]['tip_y_p95_px'], '')
        self.assertEqual(float(rows[-1]['tip_y_p95_px']), 24.0)
        self.assertEqual(rows[0]["result"], "untracked")
        self.assertEqual(sum(row["phase"] == "evaluation" for row in rows), 16)
        self.assertIn("HOVER: 0/8 triggered", output)

    def test_space_and_enter_can_start_without_mouse(self):
        for key in (32, 13):
            with self.subTest(key=key), TemporaryDirectory() as tmp:
                path, output = self.run_simulated(Path(tmp), key, complete=False)
                with path.open() as stream:
                    self.assertEqual(len(list(csv.DictReader(stream))), 1)
                self.assertIn("stopped after 1/24", output)

    def test_overlapping_motion_scores_do_not_claim_separation(self):
        training = [("TAP", 0.2, 40), ("HOVER", 0.2, 40)] * 4
        self.assertGreater(pilot.calibration_threshold(training), 0.2)
        self.assertIsNone(pilot.calibration_threshold([("TAP", None, None)] * 8))


if __name__ == "__main__":
    unittest.main()
