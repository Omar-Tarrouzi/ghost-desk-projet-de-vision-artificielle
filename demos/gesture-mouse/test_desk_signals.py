import csv
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

import numpy as np

from desk_keyboard import DeskControl, signal_plot, split_hands, suggest
from desk_report import load_session, metrics, report
from desk_signals import Calibration, Pinch, Tap
from live_mouse import LivePointer
from overlay_preview import Keyboard
from test_pinch_typing import hand


def trial(session, i, amplitude):
    start = i * 3
    session.begin(start)
    for j in range(42):
        session.feed("F", amplitude if 12 <= j < 18 else 0, start + j * 0.04)


class DeskSignalsTests(unittest.TestCase):
    def test_plot_clips_large_motion_without_drawing_over_text(self):
        frame = np.zeros((130, 960, 3), np.uint8)
        signal_plot(frame, [(0, (0.0, 0.0)), (0.5, (1.0, 0.08)), (1, (0.3, 0.1))], 0.12)
        self.assertTrue(frame[:, 704:].any())
        self.assertFalse(frame[:, :704].any())

    def test_pending_press_does_not_cross_modes(self):
        control = DeskControl()
        control.set_mode("pinch")
        control.pinches[0].update("A", 0.9, 0.1)
        control.pinches[0].update("A", 0.1, 0.2)
        control.set_mode("manual")
        control.set_mode("pinch")
        self.assertIsNone(control.pinches[0].update("A", 0.1, 0.3))

    def test_idle_does_not_cut_a_stroke_in_half(self):
        for idle in range(4, 45):
            d = Tap()
            events = [
                d.update("F", y, i * 0.04) for i, y in enumerate([0] * idle + [0.16] * 4 + [0] * 4)
            ]
            self.assertEqual(events.count("F"), 1)

    def test_inverted_camera_and_independent_validation(self):
        session = Calibration()
        for i, label in enumerate(session.LABELS[:8]):
            trial(session, i, -0.1 if label else -0.04)
        self.assertEqual(session.settings, (0.09, -1))
        for i in range(8, 12):
            trial(session, i, 0)
        self.assertTrue(session.complete)
        self.assertEqual(session.settings, (0.09, -1))
        self.assertEqual(session.validation(), [0, 0, 0, 0])

    def test_export_only_calibration_signals(self):
        session = Calibration()
        for i, label in enumerate(session.LABELS):
            trial(session, i, 0.2 if label else 0.01)
        self.assertIn("4/4", session.summary())
        with TemporaryDirectory() as temp:
            with session.save(Path(temp)).open(encoding="utf8") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len({r["trial"] for r in rows}), 12)
            self.assertEqual(rows[-1]["phase"], "test")
            for row in rows:
                self.assertEqual(row["detected"], row["expected"])
            self.assertEqual(tuple(session.validation()), session.expected)
            self.assertNotIn("key", rows[0])
            paths = list(Path(temp).glob("*.csv"))
            self.assertEqual(len(load_session(paths[0])), 4)
            self.assertIn("4/4", report(paths))

    def test_report_counts_duplicates_and_false_positives(self):
        trials = [(1, 0, 2, 0), (0, 0, 1, 0), (0, 0, 0, 0), (1, 0, 0, 0)]
        self.assertEqual(metrics(trials, 2), ["1/4", 1, 1, 1, 1, 1, "50.0%", "50.0%", "50.0%"])
        self.assertEqual(metrics(trials, 1)[6], "n.d.")

    def test_report_rejects_missing_test_trials(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "empty.csv"
            path.write_text("phase,trial\ntrain,1\n")
            with self.assertRaises(ValueError):
                load_session(path)

    def test_stale_pinch_target_expires(self):
        p = Pinch()
        p.update("A", 0.8, 0)
        for i in range(1, 7):
            p.update("Z", 0.4, i * 0.1)
        p.update("Z", 0.1, 0.7)
        self.assertIsNone(p.update("Z", 0.1, 0.8))

    def test_calibration_discards_interrupted_take(self):
        s = Calibration()
        s.begin(1)
        s.feed("A", 0, 1.1)
        s.feed(None, None, 1.2)
        self.assertIsNone(s.start)
        self.assertEqual(s.clips, [])
        s.begin(2)
        s.feed("A", 0, 2.1)
        s.feed("A", 0, 2.5)
        self.assertIsNone(s.start)

    def test_pinch_locks_key_and_requires_opening(self):
        p = Pinch()
        p.update("A", 0.9, 0)
        p.update("Z", 0.22, 0.05)
        self.assertEqual(p.update("Z", 0.2, 0.15), "A")
        self.assertIsNone(p.update("Z", 0.2, 0.25))
        p.update("A", 0.8, 0.3)
        p.update(None, None, 0.35)
        self.assertIsNone(p.update("A", 0.2, 0.4))
        self.assertIsNone(p.update("A", 0.2, 0.5))

    def test_two_independent_index_slots(self):
        def pose(x, closed):
            points = hand(x, closed=closed, y=0.12)[0]
            points[5].x, points[17].x = x - 0.08, x + 0.08
            return points

        control = DeskControl(True)
        control.set_mode("pinch")
        board = Keyboard([(0, 0), (550, 0), (550, 200), (0, 200)], 550, 200)

        def step(t, left, right):
            hands = [pose(0.1, left), pose(0.9, right)]
            if t > 0.05:
                hands.reverse()
            return control.process(board, hands, 550, 200, t)[2]

        step(0, False, False)
        step(0.05, True, False)
        self.assertEqual(step(0.15, True, False), ["A"])
        step(0.20, False, True)
        self.assertEqual(step(0.3, False, True), ["P"])
        self.assertEqual(split_hands([pose(0.1, False), pose(0.22, True)], True), [None, None])

    def test_transposed_letters(self):
        self.assertIn("salut", suggest("sault"))


class LivePointerTests(unittest.TestCase):
    def setUp(self):
        self.output = Mock()
        self.pointer = LivePointer(self.output)
        self.point = np.array([450.0, 220.0])

    def step(self, t, event=None, held=True, tracked=True):
        self.pointer.update(held, tracked, event is None, self.point, event, t)

    def arm(self):
        for t in (0, 0.2, 0.45):
            self.step(t)
        self.assertTrue(self.pointer.active)

    def test_no_input_without_deadman(self):
        for t in range(10):
            self.step(t * 0.1, held=False)
        self.assertFalse(self.output.mock_calls)

    def test_only_complete_pinch_and_scroll(self):
        self.arm()
        self.step(0.5, "down")
        self.output.send.assert_not_called()
        self.step(0.6, "up")
        self.output.send.assert_called_once_with("click")
        self.step(0.7, "scroll_down")
        self.output.send.assert_called_with("scroll_down")

    def test_interruptions_disarm_and_cancel(self):
        for kwargs in ({"held": False}, {"tracked": False}, {"event": "cancel"}):
            self.pointer.reset()
            self.arm()
            self.step(0.5, "down")
            self.step(0.6, **kwargs)
            self.step(0.7, "up")
            self.assertFalse(self.pointer.active)
            self.output.send.assert_not_called()

    def test_drag_and_long_gap_do_not_click(self):
        self.arm()
        self.step(0.55, "down")
        self.point[0] += 25
        self.step(0.65, "up")
        self.step(0.75, "right_down")
        self.step(1.2, "right_up")
        self.output.send.assert_not_called()
