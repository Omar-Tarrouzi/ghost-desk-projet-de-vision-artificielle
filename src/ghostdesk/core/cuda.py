"""Report NVIDIA driver capabilities separately from OpenCV CUDA support."""

from dataclasses import dataclass
from subprocess import SubprocessError, run
from xml.etree import ElementTree

import cv2


@dataclass(frozen=True)
class NvidiaDriver:
    gpu_names: tuple[str, ...]
    version: str | None
    cuda_version: str | None


def detect_nvidia_driver() -> NvidiaDriver | None:
    """Read the NVIDIA driver's report when nvidia-smi is available."""
    try:
        result = run(["nvidia-smi", "-q", "-x"], capture_output=True, check=True, timeout=5)
        report = ElementTree.fromstring(result.stdout)
    except (OSError, SubprocessError, ElementTree.ParseError):
        return None

    return NvidiaDriver(
        tuple(name.text for name in report.findall("./gpu/product_name") if name.text),
        report.findtext("driver_version"),
        report.findtext("cuda_version"),
    )


def opencv_cuda_device_count() -> int | None:
    """Return OpenCV's device count, or None if the query failed."""
    try:
        return cv2.cuda.getCudaEnabledDeviceCount()
    except (AttributeError, cv2.error):
        return None
