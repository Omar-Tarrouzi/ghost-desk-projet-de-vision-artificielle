import unittest

from demo_replay import replay_frames
from mouse_gestures import HandMouse
from mouse_scene import Practice


class ReplayTests(unittest.TestCase):
    def test_walkthrough_uses_recognizer_for_each_action(self):
        practice = Practice()
        mouse = HandMouse()
        events = []
        for frame, (mode, hand, caption) in enumerate(replay_frames()):
            self.assertEqual(len(hand), 21)
            self.assertTrue(all(0 <= p.x <= 1 and 0 <= p.y <= 1 for p in hand))
            self.assertTrue(caption and caption.isascii())
            if mode != practice.mode:
                mouse = HandMouse()
                practice.set_mode(mode)
            now = frame / 30
            point, event = mouse.update(hand, now, 4 / 3)
            practice.update(point, event, now)
            if event:
                events.append(event)

        self.assertLess(frame + 1, 35 * 30)
        self.assertEqual(events.count("down"), 3)
        self.assertEqual(events.count("up"), 3)
        self.assertNotIn("cancel", events)
        self.assertEqual(practice.clicks, 1)
        self.assertEqual(practice.drops, 1)
        self.assertIn("scroll_down", events)
        self.assertIn("scroll_up", events)
        self.assertGreater(practice.scroll_offset, 0)
        self.assertEqual(practice.selection, {0, 1, 3, 4})
