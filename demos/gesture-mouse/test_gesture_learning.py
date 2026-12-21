"""Regression checks with synthetic landmarks. These are not accuracy estimates."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from gesture_learning import GestureModel, GuidedCapture, ORDER, POSES, SAMPLES, features
from test_mouse_gestures import hand


def vector(label):
    return features(hand(POSES[label]), 4 / 3)


class GestureLearningTests(unittest.TestCase):
    def test_features_are_wrist_relative_and_scale_invariant(self):
        points = hand("left")
        original = features(points, 4 / 3)
        self.assertEqual(original.shape, (44,))
        np.testing.assert_array_equal(original[:2], [0, 0])
        self.assertAlmostEqual(original[-2], 0.02 / (0.30 * 4 / 3))
        for point in points:
            point.x = 0.15 + point.x * 0.75
            point.y = 0.10 + point.y * 0.75
        np.testing.assert_allclose(features(points, 4 / 3), original, atol=1e-12)

    def test_missing_degenerate_and_nonfinite_hands_are_rejected(self):
        self.assertIsNone(features(None, 1))
        self.assertIsNone(features(hand()[:-1], 1))
        points = hand()
        points[5] = points[17]
        self.assertIsNone(features(points, 1))
        points = hand()
        points[4].y = np.nan
        self.assertIsNone(features(points, 1))

    def test_lost_tracking_or_gap_discards_partial_clip_and_requires_restart(self):
        for observation, delay in ((None, 0.05), (vector(1), 0.5)):
            with self.subTest(delay=delay):
                capture = GuidedCapture()
                capture.start()
                capture.update(vector(0), 0)
                capture.update(observation, delay)
                self.assertFalse(capture.recording)
                self.assertEqual(capture.frames, [])
                capture.update(vector(0), delay + 0.05)
                self.assertEqual(capture.frames, [])
                self.assertEqual(capture.pose, ORDER[0])
                capture.start()
                for i in range(SAMPLES):
                    capture.update(vector(0), 1 + i / 30)
                self.assertEqual(len(capture.clips), 1)
                self.assertEqual(capture.pose, ORDER[1])

    def test_guided_capture_and_profile_round_trip(self):
        capture = GuidedCapture()
        for clip, label in enumerate(ORDER):
            self.assertEqual(capture.pose, label)
            capture.start()
            for frame in range(SAMPLES):
                model = capture.update(vector(label), clip + frame / 30)
                if clip < len(ORDER) - 1 or frame < SAMPLES - 1:
                    self.assertIsNone(model)
            self.assertFalse(capture.recording)
        self.assertEqual(model.hits, 4)
        np.testing.assert_array_equal(model.confusion, np.eye(4))
        with TemporaryDirectory() as directory:
            path = Path(directory) / "results" / "test.npz"
            model.save(path)
            loaded = GestureModel.load(path)
        np.testing.assert_array_equal(loaded.clips, model.clips)
        np.testing.assert_array_equal(loaded.confusion, model.confusion)
        self.assertIsNone(loaded.predict(None))
        for label, name in enumerate(POSES):
            self.assertEqual(loaded.predict(vector(label)), name)

    def test_wrong_validation_poses_change_scores_but_never_training(self):
        clips = np.repeat([vector(label) for label in ORDER], SAMPLES, axis=0)
        clips = clips.reshape(len(ORDER), SAMPLES, 44)
        original = GestureModel(clips.copy())
        # Reverse the majority vote on every held-out gesture.
        for pos, label in enumerate(ORDER[4:], start=4):
            clips[pos, :SAMPLES // 2 + 1] = vector((label + 1) % 4)
        changed = GestureModel(clips)
        self.assertEqual(changed.svm.shape_fit_, (4 * SAMPLES, 44))
        np.testing.assert_array_equal(changed.svm.support_vectors_, original.svm.support_vectors_)
        np.testing.assert_array_equal(changed.confusion, np.roll(np.eye(4), 1, axis=1))
        self.assertEqual(changed.hits, 0)

    def test_malformed_profiles_are_rejected(self):
        with self.assertRaises(ValueError):
            GestureModel(np.zeros((7, SAMPLES, 44)))
        with self.assertRaises(ValueError):
            GestureModel(np.full((8, SAMPLES, 44), np.nan))
