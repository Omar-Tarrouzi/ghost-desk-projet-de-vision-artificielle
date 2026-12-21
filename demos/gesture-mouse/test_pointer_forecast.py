import unittest

import numpy as np

from pointer_forecast import PointerForecast


class PointerForecastTests(unittest.TestCase):
    def test_irregular_frames_score_only_when_target_time_is_bracketed(self):
        model = PointerForecast()

        def position(t):
            return np.array([100 + 30 * t, 200 + 40 * t])

        self.assertIsNone(model.update(position(0), 0))
        for t in (0.04, 0.09, 0.14):
            np.testing.assert_allclose(model.update(position(t), t), position(t + 0.12))
        self.assertEqual(model.count, 0)
        self.assertIsNone(model.mae)
        self.assertIsNone(model.baseline_mae)
        # Forecasts for t=0.16 and t=0.21 are now measurable, t=0.26 is not.
        model.update(position(0.24), 0.24)
        self.assertEqual(model.count, 2)
        self.assertAlmostEqual(model.mae, 0)
        self.assertAlmostEqual(model.baseline_mae, 6)

    def test_stopping_abruptly_favors_baseline(self):
        model = PointerForecast()
        model.update([0, 0], 0)
        prediction = model.update([3, 4], 0.05)
        np.testing.assert_allclose(prediction, [10.2, 13.6])
        prediction[:] = 0  # A display layer must not change the recorded forecast.
        model.update([3, 4], 0.2)
        self.assertEqual(model.count, 1)
        self.assertAlmostEqual(model.mae, 12)
        self.assertAlmostEqual(model.baseline_mae, 0)

    def test_loss_and_clock_discontinuities_drop_pending_forecasts(self):
        for point, t in ((None, 0.21), ([np.nan, 0], 0.21), ([0, 0], 0.6),
                         ([0, 0], 0.2), ([0, 0], 0.19)):
            with self.subTest(point=point, t=t):
                model = PointerForecast()
                for previous in (0, 0.05, 0.2):
                    model.update([11, 22], previous)
                self.assertEqual(model.count, 1)
                self.assertIsNone(model.update(point, t))
                model.update([30, 40], t + 0.15)
                self.assertEqual(model.count, 1)
                self.assertAlmostEqual(model.mae, 0)
                self.assertAlmostEqual(model.baseline_mae, 0)

    def test_prediction_clips_to_last_visible_pixel(self):
        model = PointerForecast()
        model.update([910, 50], 0)
        np.testing.assert_equal(model.update([950, 10], 0.05), [959, 0])
        model.update(None, 0.1)
        self.assertIsNone(model.update([50, 570], 0.15))
        np.testing.assert_equal(model.update([10, 610], 0.2), [0, 619])


if __name__ == "__main__":
    unittest.main()
