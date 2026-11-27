"""Run GhostDesk's camera preview and diagnostics."""

import argparse

import cv2

from ghostdesk.core.camera import CameraError, camera_devices, open_camera, read_frame, resolve_camera
from ghostdesk.core.cuda import detect_nvidia_driver, opencv_cuda_device_count


def list_cameras() -> None:
    """List Windows camera names and backend-specific OpenCV selectors."""
    devices = camera_devices()
    for device in devices:
        print(f"--camera {device.selector}   {device.name} ({device.backend})")
    if not devices:
        print("No Windows cameras listed. Check the USB webcam mode or camera bridge, then reconnect.")


def preview(index: int) -> None:
    title = "GhostDesk Camera - Esc to close"
    with open_camera(index) as capture:
        cv2.namedWindow(title, cv2.WINDOW_AUTOSIZE)
        try:
            while True:
                frame, _ = read_frame(capture)
                cv2.imshow(title, frame)
                if cv2.waitKey(1) & 0xFF == 27:
                    break
                if cv2.getWindowProperty(title, cv2.WND_PROP_VISIBLE) < 1:
                    break
        finally:
            cv2.destroyAllWindows()


def check_cuda() -> None:
    driver = detect_nvidia_driver()
    if driver is None:
        print("NVIDIA driver report unavailable.")
    else:
        print(f"NVIDIA GPUs: {', '.join(driver.gpu_names) or 'none listed'}")
        print(f"NVIDIA driver: {driver.version or 'unknown'}")
        print(f"CUDA version supported by driver: {driver.cuda_version or 'unknown'}")

    count = opencv_cuda_device_count()
    if count is None:
        print("OpenCV CUDA device query unavailable.")
    elif count < 0:
        print("OpenCV CUDA driver missing or incompatible.")
    else:
        print(f"OpenCV CUDA devices: {count}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command, help_text in (
        ("preview", "Show the live camera feed"),
        ("check-camera", "Read one frame without opening a window"),
    ):
        camera_parser = commands.add_parser(command, help=help_text)
        camera_parser.add_argument("--camera", default="0", help="Camera name or numeric ID (default: 0)")
    commands.add_parser("list-cameras", help="List Windows camera names and camera IDs")
    id_parser = commands.add_parser("camera-id", help="Print the numeric ID for a Windows camera name")
    id_parser.add_argument("name", help="Full or unique partial camera name")
    commands.add_parser("check-cuda", help="Report NVIDIA and OpenCV CUDA availability")
    args = parser.parse_args()

    try:
        if args.command == "preview":
            preview(resolve_camera(args.camera))
        elif args.command == "check-camera":
            with open_camera(resolve_camera(args.camera)) as capture:
                frame, _ = read_frame(capture)
            height, width = frame.shape[:2]
            print(f"Camera {args.camera}: {width} x {height}")
        elif args.command == "list-cameras":
            list_cameras()
        elif args.command == "camera-id":
            print(resolve_camera(args.name))
        else:
            check_cuda()
    except (CameraError, cv2.error) as error:
        parser.exit(1, f"GhostDesk: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
