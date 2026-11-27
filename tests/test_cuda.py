import unittest
from subprocess import CompletedProcess
from unittest.mock import patch

from ghostdesk.core.cuda import NvidiaDriver, detect_nvidia_driver, opencv_cuda_device_count


class CudaTests(unittest.TestCase):
    @patch("ghostdesk.core.cuda.run")
    def test_reads_driver_report(self, run):
        report = b"""
        <nvidia_smi_log>
            <driver_version>565.90</driver_version>
            <cuda_version>12.7</cuda_version>
            <gpu><product_name>Test GPU</product_name></gpu>
        </nvidia_smi_log>
        """
        run.return_value = CompletedProcess(["nvidia-smi"], 0, stdout=report)

        self.assertEqual(detect_nvidia_driver(), NvidiaDriver(("Test GPU",), "565.90", "12.7"))

    @patch("ghostdesk.core.cuda.run", side_effect=FileNotFoundError)
    def test_missing_nvidia_smi(self, run):
        self.assertIsNone(detect_nvidia_driver())

    @patch("ghostdesk.core.cuda.cv2.cuda.getCudaEnabledDeviceCount", return_value=0)
    def test_opencv_can_have_no_cuda_devices(self, get_count):
        self.assertEqual(opencv_cuda_device_count(), 0)
