import io
import sys
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import DEFAULT, patch

import numpy as np

import cv2
from ghostdesk.__main__ import main, preview
from ghostdesk.core.camera import CameraDevice, CameraError, open_camera, read_frame, resolve_camera


class CameraTests(unittest.TestCase):
    @patch("ghostdesk.core.camera.camera_devices")
    def test_named_selection_across_backends_and_absent_device(self, devices):
        devices.return_value = [
            CameraDevice(1400, "Integrated Webcam", "Media Foundation"),
            CameraDevice(1401, "Camo Camera", "Media Foundation"),
            CameraDevice(701, "Camo Camera", "DirectShow"),
        ]
        self.assertEqual(resolve_camera("cAMo"), 1401)
        with self.assertRaises(CameraError):
            resolve_camera("unconnected phone")
        devices.return_value.append(CameraDevice(702, "Camo Camera", "DirectShow"))
        with self.assertRaises(CameraError):
            resolve_camera("Camo")

    @unittest.skipUnless(sys.platform == "win32", "Windows camera discovery")
    @patch("cv2_enumerate_cameras.enumerate_cameras")
    def test_discovered_camera_id_opens_the_same_backend_and_index(self, enumerate_cameras):
        devices = {
            cv2.CAP_MSMF: [SimpleNamespace(index=0, name="Laptop")],
            cv2.CAP_DSHOW: [SimpleNamespace(index=1, name="USB phone")],
        }
        enumerate_cameras.side_effect = devices.__getitem__
        with patch.object(cv2.videoio_registry, "getCameraBackends", return_value=tuple(devices)):
            with patch.object(sys, "argv", ["ghostdesk", "list-cameras"]), redirect_stdout(io.StringIO()) as listing:
                self.assertEqual(main(), 0)
        selected = next(line.split()[1] for line in listing.getvalue().splitlines() if "USB phone" in line)
        self.assertEqual(int(selected), cv2.CAP_DSHOW + 1)
        with patch.object(cv2, "VideoCapture") as capture, redirect_stdout(io.StringIO()):
            capture.return_value.read.return_value = (True, np.zeros((24, 32, 3), dtype=np.uint8))
            with patch.object(sys, "argv", ["ghostdesk", "check-camera", "--camera", selected]):
                self.assertEqual(main(), 0)
        capture.assert_called_once_with(int(selected))
        capture.return_value.release.assert_called_once()

    @patch("ghostdesk.core.camera.monotonic", return_value=12.5)
    @patch("ghostdesk.core.camera.cv2.VideoCapture")
    def test_reads_frame_and_releases_camera(self, video_capture, clock):
        frame = np.zeros((24, 32, 3), dtype=np.uint8)
        capture = video_capture.return_value
        capture.read.return_value = (True, frame)

        with open_camera(1) as opened:
            image, timestamp = read_frame(opened)

        video_capture.assert_called_once_with(1)
        self.assertIs(image, frame)
        self.assertEqual(timestamp, 12.5)
        capture.release.assert_called_once()

    @patch("ghostdesk.core.camera.cv2.VideoCapture")
    def test_releases_camera_when_open_fails(self, video_capture):
        capture = video_capture.return_value
        capture.isOpened.return_value = False

        with self.assertRaises(CameraError), open_camera(0):
            self.fail("Capture opened unexpectedly")

        capture.release.assert_called_once()

    @patch("ghostdesk.core.camera.cv2.VideoCapture")
    def test_releases_camera_when_frame_is_missing(self, video_capture):
        capture = video_capture.return_value
        capture.read.return_value = (False, None)

        with self.assertRaises(CameraError), open_camera(0) as opened:
            read_frame(opened)

        capture.release.assert_called_once()

    @patch.multiple(
        "ghostdesk.__main__.cv2",
        namedWindow=DEFAULT,
        imshow=DEFAULT,
        waitKey=DEFAULT,
        destroyAllWindows=DEFAULT,
    )
    @patch("ghostdesk.core.camera.cv2.VideoCapture")
    def test_preview_exits_on_escape(self, video_capture, **gui):
        frame = np.zeros((24, 32, 3), dtype=np.uint8)
        capture = video_capture.return_value
        capture.read.return_value = (True, frame)
        gui["waitKey"].return_value = 27

        preview(0)

        self.assertIs(gui["imshow"].call_args.args[1], frame)
        gui["destroyAllWindows"].assert_called_once()
        capture.release.assert_called_once()
