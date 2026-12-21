import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import cv2
import numpy as np

import overlay_preview as preview


class OverlayTests(unittest.TestCase):
    corners = [(110, 100), (530, 130), (590, 400), (55, 355)]

    def test_oblique_desk_hits_and_outside(self):
        matrix = preview.desk_transform(self.corners, 640, 480)
        board = preview.Keyboard(self.corners, 640, 480)
        tips = preview.project(matrix, [(0.75, 0.5), (9.75, 0.5), (3, 3.5), (-0.1, 1)])
        self.assertEqual(board.hovered(tips.tolist()), {"A", "P", "SPACE"})

    def test_invalid_calibrations(self):
        a, b, c, d = self.corners
        for corners in ([a, c, b, d], [a, b, b, d], [a, d, c, b],
                        [(1, 1), (4, 1), (4, 4), (1, 4)]):
            with self.subTest(corners=corners), self.assertRaises(ValueError):
                preview.desk_transform(corners, 640, 480)

    def test_live_loop_handles_four_clicks_and_two_hands(self):
        camera = Mock()
        camera.read.side_effect = [(True, np.zeros((480, 640, 3), dtype=np.uint8)) for _ in range(5)]
        hand = [SimpleNamespace(x=0.5, y=0.5)] * 21
        shown = []
        with patch.object(cv2, "namedWindow"), patch.object(cv2, "setMouseCallback") as callback, \
                patch.object(cv2, "getWindowProperty", return_value=1), \
                patch.object(cv2, "imshow", side_effect=lambda name, image: shown.append(image)), \
                patch.object(preview, "landmarks", return_value=[hand, hand]) as detect:
            def step(_):
                if len(shown) == 5:
                    return 27
                x, y = self.corners[len(shown) - 1]
                callback.call_args.args[1](cv2.EVENT_LBUTTONDOWN, x, y, 0, None)
                return -1

            with patch.object(cv2, "waitKey", side_effect=step):
                preview.run_preview(camera, object())
        detect.assert_called_once()
        self.assertEqual(len(preview.fingertip_pixels([hand, hand], 640, 480)), 10)
        self.assertGreater(np.count_nonzero(shown[-1][:480]), 1000)


if __name__ == "__main__":
    unittest.main()
