import unittest
from types import SimpleNamespace

import numpy as np

from mouse_gestures import HandMouse, scroll_pose


def hand(pose="neutral", dy=0):
    points = [SimpleNamespace(x=0.5, y=0.6) for _ in range(21)]
    points[0] = SimpleNamespace(x=0.5, y=0.9)
    points[4] = SimpleNamespace(x=0.8, y=0.6)
    for base, x in ((5, 0.35), (9, 0.5), (13, 0.6), (17, 0.65)):
        points[base] = SimpleNamespace(x=x, y=0.6)
        points[base + 1] = SimpleNamespace(x=x, y=0.45)
        points[base + 2] = SimpleNamespace(x=x, y=0.35)
        points[base + 3] = SimpleNamespace(x=x, y=0.25)
    if pose == "left":
        points[4] = SimpleNamespace(x=0.35, y=0.27)
    if pose == "right":
        points[4] = SimpleNamespace(x=0.51, y=0.25)
    if pose == "scroll":
        points[16].y = points[20].y = 0.64
    for point in points:
        point.y += dy
    return points


class ExtendedGesturesTests(unittest.TestCase):
    def test_v_coach_tracks_arming_finger_and_confirmation(self):
        mouse = HandMouse()
        mouse.update(hand("scroll"), 0, 1)
        self.assertIn("Ouvrez",mouse.scroll_hint)
        mouse.update(hand(),.05,1)
        mouse.update(hand(),.10,1)
        self.assertIn("annulaire",mouse.scroll_hint)
        mouse.update(hand("scroll"),.15,1)
        mouse.update(hand("scroll"),.3,1)
        self.assertIn("immobile",mouse.scroll_hint)
        mouse.update(hand("scroll"),.48,1)
        mouse.update(hand("scroll"),.52,1)
        self.assertIn("actif",mouse.scroll_hint)
        mouse.update(None,.6,1)
        self.assertFalse(mouse.scroll_hint)

    def begin(self, pose):
        mouse = HandMouse()
        mouse.update(hand(), 0, 1)
        mouse.update(hand(pose), 0.1, 1)
        event = mouse.update(hand(pose), 0.22, 1)[1]
        return mouse, event

    def test_middle_pinch_emits_only_right_edges_and_freezes_pointer(self):
        mouse, event = self.begin("right")
        self.assertEqual(event, "right_down")
        start = mouse.point.copy()
        self.assertIsNone(mouse.update(hand("right", 0.08), 0.3, 1)[1])
        np.testing.assert_array_equal(mouse.point, start)
        self.assertFalse(mouse.pressed)
        self.assertTrue(mouse.right_pressed)
        self.assertEqual(mouse.update(hand(), 0.4, 1)[1], "right_up")
        self.assertIsNone(mouse.update(hand(), 0.5, 1)[1])

    def test_index_pinch_has_priority_until_released(self):
        mouse, event = self.begin("left")
        self.assertEqual(event, "down")
        self.assertEqual(mouse.update(hand("right"), 0.3, 1)[1], "up")
        self.assertIsNone(mouse.update(hand("right"), 0.42, 1)[1])
        self.assertFalse(mouse.right_pressed)
        mouse.update(hand(), 0.5, 1)
        mouse.update(hand("right"), 0.6, 1)
        self.assertEqual(mouse.update(hand("right"), 0.72, 1)[1], "right_down")

    def test_scroll_requires_pose_hold_and_moves_in_both_directions(self):
        mouse = HandMouse()
        mouse.update(hand(), 0, 1)
        start = mouse.point.copy()
        mouse.update(hand("scroll"), 0.1, 1)
        mouse.update(hand("scroll"), 0.3, 1)
        self.assertFalse(mouse.scrolling)
        mouse.update(hand("scroll"), 0.42, 1)
        self.assertTrue(mouse.scrolling)
        self.assertEqual(mouse.update(hand("scroll", 0.04), 0.5, 1)[1], "scroll_down")
        self.assertIsNone(mouse.update(hand("scroll", 0.04), 0.55, 1)[1])
        self.assertEqual(mouse.update(hand("scroll", -0.01), 0.6, 1)[1], "scroll_up")
        np.testing.assert_array_equal(mouse.point, start)
        mouse.update(hand("left"), 0.7, 1)
        mouse.update(hand("left"), 0.9, 1)
        self.assertFalse(mouse.pressed)
        self.assertFalse(mouse.scrolling)

    def test_tracking_loss_cancels_right_hold_and_requires_open_hand(self):
        mouse, _ = self.begin("right")
        self.assertEqual(mouse.update(None, 0.3, 1)[1], "cancel")
        self.assertFalse(mouse.right_pressed)
        mouse.update(hand("right"), 0.4, 1)
        self.assertIsNone(mouse.update(hand("right"), 0.6, 1)[1])
        self.assertFalse(mouse.right_pressed)

    def test_initial_v_and_closed_hand_cannot_start_gesture(self):
        for pose in ("left", "right", "scroll"):
            with self.subTest(pose=pose):
                mouse = HandMouse()
                for i in range(8):
                    self.assertIsNone(mouse.update(hand(pose), i * 0.1, 1)[1])
                self.assertFalse(mouse.pressed or mouse.right_pressed or mouse.scrolling)

    def test_legacy_left_fixture_remains_usable(self):
        points = [SimpleNamespace(x=0.5, y=0.5) for _ in range(21)]
        points[5].x, points[17].x, points[4].x = 0.35, 0.65, 0.8
        mouse = HandMouse()
        mouse.update(points, 0, 1)
        points[4].x = 0.52
        mouse.update(points, 0.1, 1)
        self.assertEqual(mouse.update(points, 0.22, 1)[1], "down")
        points[4].x = 0.8
        self.assertEqual(mouse.update(points, 0.3, 1)[1], "up")


if __name__ == "__main__":
    unittest.main()
