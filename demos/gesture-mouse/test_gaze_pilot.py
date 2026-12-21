import unittest

import numpy as np

from gaze_pilot import ANCHORS, CALIBRATION, GazeMap, ORDER, VALIDATION, drift_offset, summarize, tile


class GazePilotTests(unittest.TestCase):
    def test_correct_shared_drift_despite_one_bad_anchor(self):
        measured = np.asarray(ANCHORS) + [0.03, 0.15]
        measured[0] -= 0.4
        adjustment = drift_offset(measured)
        raw = np.asarray([VALIDATION[i] for i in ORDER]) + [0.03, 0.15]
        self.assertLess(summarize(raw)[0], 9)
        self.assertEqual(summarize(raw + adjustment)[0], 9)

    def test_inconsistent_vertical_drift_and_large_horizontal_offset(self):
        measured = np.asarray(ANCHORS) + [[0.4, -0.1], [0.4, 0.1], [0.4, 0.3]]
        np.testing.assert_allclose(drift_offset(measured), [-1/6, 0])

    def test_calibration_generalizes_to_separate_locations_in_linear_example(self):
        features = lambda coordinates: np.asarray(coordinates) * [0.15, 0.09] + [-0.08, 0.02]
        model = GazeMap(features(CALIBRATION))
        hits, median, _ = summarize([model.predict(features(VALIDATION[i])) for i in ORDER])
        self.assertEqual(hits, 9)
        self.assertLess(median, 10)

    def test_constant_eye_features_cannot_calibrate(self):
        with self.assertRaises(ValueError):
            GazeMap(np.ones((len(CALIBRATION), 2)))

    def test_gaze_beyond_board_does_not_select_edge_tile(self):
        self.assertEqual(tile(np.array([1.01, 0.5])), 5)
        self.assertIsNone(tile(np.array([1.10, 0.5])))
        self.assertEqual(tile(np.array([0.82, 0.82])), 8)
