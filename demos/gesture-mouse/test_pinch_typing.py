import unittest
from types import SimpleNamespace

import numpy as np

from pinch_typing import PinchInput
from swipe_keyboard import KEYBOARD_BOUNDS


def hand(x, *, closed=False, y=0.5):
    points = [SimpleNamespace(x=0.5, y=0.5) for _ in range(21)]
    points[5].x, points[17].x = 0.42, 0.58
    points[8] = SimpleNamespace(x=x, y=y)
    points[4] = SimpleNamespace(x=x - (0.025 if closed else 0.13), y=y)
    return [points]


def target(point):
    return "a" if point[0] < 450 else "b"


class PinchInputTests(unittest.TestCase):
    def test_cursor_is_confined_and_open_hand_can_cross_keyboard(self):
        control = PinchInput(KEYBOARD_BOUNDS)
        point, _ = control.update(hand(-0.1, y=-0.1), 0, 1, target)
        np.testing.assert_array_equal(point, KEYBOARD_BOUNDS[0])
        for i in range(1, 13):
            point, _ = control.update(hand(1.2, y=1.2), i * 0.04, 1, target)
        self.assertTrue(np.all(point <= KEYBOARD_BOUNDS[1]))
        np.testing.assert_allclose(point, KEYBOARD_BOUNDS[1], atol=0.01)

    def test_pinch_locks_original_key_and_fires_once(self):
        control = PinchInput(KEYBOARD_BOUNDS)
        aimed, _ = control.update(hand(0.3), 0, 1, target)
        control.update(hand(0.75, closed=True), 0.1, 1, target)
        held, key = control.update(hand(0.75, closed=True), 0.18, 1, target)
        np.testing.assert_array_equal(aimed, held)
        self.assertEqual(key, "a")
        self.assertIsNone(control.update(hand(0.75, closed=True), 0.24, 1, target)[1])

    def test_missing_hand_disarms_pending_key(self):
        control = PinchInput(KEYBOARD_BOUNDS)
        control.update(hand(0.3), 0, 1, target)
        control.update(hand(0.3, closed=True), 0.1, 1, target)
        control.update([], 0.13, 1, target)
        self.assertIsNone(control.update(hand(0.3, closed=True), 0.22, 1, target)[1])
