"""Standalone gesture exercises with a camera-controlled cursor."""

import argparse
from pathlib import Path
from time import monotonic

import cv2

import mediapipe as mp
from mouse_gestures import HandMouse
from mouse_scene import Practice, draw, contains, TABS, TARGET, DROP, WIDTH, HEIGHT


def make_tracker(model):
    options = mp.tasks.vision.HandLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(model)),
        running_mode=mp.tasks.vision.RunningMode.VIDEO,
        num_hands=1,
    )
    return mp.tasks.vision.HandLandmarker.create_from_options(options)


def landmarks(tracker, frame, timestamp):
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    return tracker.detect_for_video(image, timestamp).hand_landmarks



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera", type=int, default=0)
    args = parser.parse_args()
    title = "GhostDesk - souris gestuelle"
    model = Path(__file__).with_name("hand_landmarker.task")
    if not model.is_file():
        parser.exit(1, "Modele manquant. Telechargez hand_landmarker.task comme indique dans le README.\n")
    camera = cv2.VideoCapture(args.camera)
    try:
        if not camera.isOpened():
            raise RuntimeError("Camera indisponible. Fermez les autres apercus.")
        with make_tracker(model) as tracker:
            mouse, practice = HandMouse(), Practice()
            timestamp = -1
            paused = False
            pending_mode = None

            def click_tab(event, x, y, flags, userdata):
                nonlocal pending_mode
                if event == cv2.EVENT_LBUTTONDOWN:
                    pending_mode = next((i for i, rect in enumerate(TABS) if contains(rect, (x, y))), None)

            cv2.namedWindow(title, cv2.WINDOW_AUTOSIZE)
            cv2.setMouseCallback(title, click_tab)
            print("Demo ouverte: 1 clics, 2 glisser, 3 defiler, 4 selection. Espace pause.", flush=True)
            while True:
                ok, frame = camera.read()
                if not ok or frame is None or not frame.size:
                    raise RuntimeError("La camera a cesse de fournir des images.")
                frame = cv2.flip(frame, 1)
                h, w = frame.shape[:2]
                now = monotonic()
                timestamp = max(timestamp + 1, int(now * 1000))
                hands = landmarks(tracker, frame, timestamp) if not paused else []
                hand = hands[0] if hands else None
                old_mode = practice.mode
                if pending_mode is not None:
                    practice.set_mode(pending_mode)
                    pending_mode = None
                    mouse = HandMouse()
                point, event = mouse.update(hand, now, w / h)
                if not paused:
                    practice.update(point, event, now)
                if practice.mode != old_mode:
                    mouse = HandMouse()
                cv2.imshow(title, draw(practice, point, mouse, frame, hand is not None, paused))
                key = cv2.waitKey(1) & 0xff
                if key == 27 or cv2.getWindowProperty(title, cv2.WND_PROP_VISIBLE) < 1:
                    break
                if key in (ord("r"), ord("R")):
                    mode = practice.mode
                    mouse, practice = HandMouse(), Practice()
                    practice.set_mode(mode)
                elif ord("1") <= key <= ord("4"):
                    practice.set_mode(key - ord("1"))
                    mouse = HandMouse()
                elif key == 32:
                    paused = not paused
                    practice.cancel()
                    mouse = HandMouse()
                    practice.message = "Controle en pause" if paused else "Ouvrez la main pour reprendre."
    finally:
        camera.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
