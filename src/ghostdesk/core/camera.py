"""OpenCV camera capture shared by the preview and future hand tracking."""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
import sys
from time import monotonic

import cv2
from cv2.typing import MatLike


class CameraError(RuntimeError):
    """The camera could not be opened or read."""


@dataclass(frozen=True)
class CameraDevice:
    selector: int
    name: str
    backend: str


def camera_devices() -> list[CameraDevice]:
    if sys.platform != "win32":
        raise CameraError("Named camera discovery is available on Windows.")
    from cv2_enumerate_cameras import enumerate_cameras

    devices = []
    backends = cv2.videoio_registry.getCameraBackends()
    for backend, label in ((cv2.CAP_MSMF, "Media Foundation"), (cv2.CAP_DSHOW, "DirectShow")):
        if backend in backends:
            for camera in enumerate_cameras(backend):
                # OpenCV CAP_ANY accepts the backend ID plus its local index.
                devices.append(CameraDevice(backend + camera.index, camera.name, label))
    return devices


def resolve_camera(value: str) -> int:
    query = value.strip().casefold()
    if query.isdecimal():
        return int(query)
    devices = camera_devices()
    exact = [device for device in devices if device.name.casefold() == query]
    matches = exact or [device for device in devices if query and query in device.name.casefold()]
    if not matches:
        raise CameraError(f"No camera matches '{value}'. Run list-cameras to see available cameras.")
    names = {device.name.casefold() for device in matches}
    if len(names) > 1 or len({device.backend for device in matches}) < len(matches):
        raise CameraError(f"Ambiguous camera '{value}'. Use a numeric ID from list-cameras.")
    return matches[0].selector


@contextmanager
def open_camera(index: int) -> Iterator[cv2.VideoCapture]:
    """Open one camera and release it when the caller finishes."""
    capture = cv2.VideoCapture(index)
    try:
        if not capture.isOpened():
            raise CameraError(f"Cannot open camera {index}.")
        yield capture
    finally:
        capture.release()


def read_frame(capture: cv2.VideoCapture) -> tuple[MatLike, float]:
    """Read a BGR frame and record when it reached GhostDesk."""
    ok, frame = capture.read()
    if not ok or frame is None or frame.size == 0:
        raise CameraError("The camera did not return a frame.")
    return frame, monotonic()
