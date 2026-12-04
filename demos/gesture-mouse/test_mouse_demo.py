import unittest
from types import SimpleNamespace

import numpy as np

from mouse_demo import HandMouse, Practice, TARGET


def hand(closed=False, offset=0):
    points = [SimpleNamespace(x=0.5 + offset, y=0.5) for _ in range(21)]
    points[5].x = 0.35 + offset
    points[17].x = 0.65 + offset
    points[4].x = (0.52 if closed else 0.8) + offset
    return points


class MouseDemoTests(unittest.TestCase):
    def test_one_pinch_produces_one_down_and_up(self):
        mouse = HandMouse()
        self.assertIsNone(mouse.update(hand(), 0, 1)[1])
        self.assertIsNone(mouse.update(hand(True), 0.1, 1)[1])
        self.assertEqual(mouse.update(hand(True), 0.22, 1)[1], "down")
        self.assertIsNone(mouse.update(hand(True), 0.30, 1)[1])
        self.assertEqual(mouse.update(hand(), 0.40, 1)[1], "up")
        self.assertIsNone(mouse.update(hand(), 0.50, 1)[1])

    def test_tracking_loss_requires_reopening(self):
        mouse = HandMouse()
        mouse.update(hand(), 0, 1)
        mouse.update(hand(True), 0.1, 1)
        mouse.update(hand(True), 0.22, 1)
        self.assertEqual(mouse.update(None, 0.25, 1)[1], "cancel")
        self.assertIsNone(mouse.update(hand(True), 0.3, 1)[1])
        self.assertIsNone(mouse.update(hand(True), 0.5, 1)[1])
        self.assertFalse(mouse.pressed)

    def test_long_gap_cancels_and_drag_moves(self):
        mouse = HandMouse()
        mouse.update(hand(), 0, 1)
        mouse.update(hand(True), 0.1, 1)
        start, _ = mouse.update(hand(True), 0.22, 1)
        end, _ = mouse.update(hand(True, 0.1), 0.3, 1)
        self.assertGreater(end[0], start[0])
        self.assertEqual(mouse.update(hand(True), 0.9, 1)[1], "cancel")

    def test_target_click_drag_drop_and_cancel(self):
        practice = Practice()
        target = np.array([750., 230.])
        practice.update(target, "down")
        practice.update(target, "up")
        self.assertEqual(practice.clicks, 1)
        practice.set_mode(1)
        practice.update(np.array([170., 410.]), "down")
        practice.update(np.array([680., 420.]), None)
        practice.update(np.array([680., 420.]), "up")
        self.assertEqual(practice.drops, 1)
        practice.update(practice.card + 20, "down")
        practice.update(practice.card + 20, "up")
        self.assertEqual(practice.drops, 1)
        original = practice.card.copy()
        practice.update(original + 20, "down")
        practice.update(np.array([200., 200.]), None)
        practice.update(np.array([200., 200.]), "cancel")
        np.testing.assert_array_equal(practice.card, original)

    def test_right_and_double_click(self):
        practice = Practice()
        target = np.array([750., 230.])
        for now in (1, 1.2):
            practice.update(target, "down", now)
            practice.update(target, "up", now)
        self.assertEqual(practice.double_clicks, 1)
        practice.update(target, "right_down", 2)
        practice.update(target, "right_up", 2.2)
        self.assertEqual(practice.right_clicks, 1)
        self.assertIsNotNone(practice.menu)

    def test_scroll_and_rectangle_selection(self):
        practice = Practice()
        practice.set_mode(2)
        practice.update(np.array([480., 310.]), "scroll_down")
        self.assertEqual(practice.scroll_offset, 1)
        practice.set_mode(3)
        practice.update(np.array([420., 230.]), "down")
        practice.update(np.array([720., 480.]), "up")
        self.assertEqual(practice.selection, {0, 1, 3, 4})


if __name__ == "__main__":
    unittest.main()
