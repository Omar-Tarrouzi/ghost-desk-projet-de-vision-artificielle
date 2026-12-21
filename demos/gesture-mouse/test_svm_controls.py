import unittest

from gesture_learning import GestureModel, ORDER, POSES, SAMPLES, features
from mouse_gestures import HandMouse
from test_mouse_gestures import hand


class SvmControlTests(unittest.TestCase):
    def test_learned_pose_drives_controls_with_temporal_confirmation(self):
        model = GestureModel([[features(hand(POSES[i]), 1)] * SAMPLES for i in ORDER])
        mouse = HandMouse()

        def update(pose, t, dy=0):
            points = hand(pose, dy)
            predicted = model.predict(features(points, 1))
            return mouse.update(points, t, 1, pose=predicted)[1]

        self.assertIsNone(update("open", 0))
        self.assertIsNone(update("left", 0.05))
        self.assertEqual(update("left", 0.17), "down")
        self.assertEqual(update("open", 0.20), "up")
        update("open", 0.25)
        update("right", 0.30)
        self.assertEqual(update("right", 0.45), "right_down")
        self.assertEqual(update("open", 0.5), "right_up")
        update("open", 0.55)
        update("scroll", 0.60)
        update("scroll", 0.80)
        self.assertFalse(mouse.scrolling)
        update("scroll", 0.95)
        self.assertEqual(update("scroll", 1.00, 0.05), "scroll_down")
        self.assertEqual(mouse.update(None, 1.05, 1)[1], "cancel")

    def test_class_override_is_not_a_rule_fallback(self):
        mouse = HandMouse()
        mouse.update(hand(), 0, 1, pose="open")
        mouse.update(hand(), 0.05, 1, pose="left")
        self.assertEqual(mouse.update(hand(), 0.18, 1, pose="left")[1], "down")
