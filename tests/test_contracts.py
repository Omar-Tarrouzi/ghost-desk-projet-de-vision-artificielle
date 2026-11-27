import unittest
from ghostdesk.core.events import EventType, HandObservation, InteractionEvent, Point3D


class ContractTests(unittest.TestCase):
    def test_hand_and_key_event(self):
        hand = HandObservation((Point3D(0.5, 0.5, 0.0),) * 21, 1.0, 640, 480)
        event = InteractionEvent(EventType.KEY_PRESS, hand.timestamp_s, {"key": "a"})
        self.assertEqual(event.payload["key"], "a")

    def test_invalid_landmark_count(self):
        with self.assertRaises(ValueError):
            HandObservation((), 1.0, 640, 480)

    def test_invalid_dimensions(self):
        with self.assertRaises(ValueError):
            HandObservation((Point3D(0, 0, 0),) * 21, 1.0, 0, 480)

    def test_nonfinite_point(self):
        with self.assertRaises(ValueError):
            Point3D(float("nan"), 0, 0)

    def test_invalid_event_type(self):
        with self.assertRaises(ValueError):
            InteractionEvent("KEY_PRESS", 1.0, {"key": "a"})

    def test_invalid_confidence(self):
        with self.assertRaises(ValueError):
            InteractionEvent(EventType.KEY_PRESS, 1.0, {"key": "a"}, 1.1)


if __name__ == "__main__":
    unittest.main()
