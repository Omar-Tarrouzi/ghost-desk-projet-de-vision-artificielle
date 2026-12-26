"""Explicit Windows pointer session. F8 is a hold-to-run switch, never a toggle."""

import ctypes
import sys
from threading import Event, Thread
from time import monotonic

import cv2
import numpy as np

from mouse_gestures import HEIGHT, WIDTH, HandMouse


class WindowsOutput:
    def __init__(self):
        self.api = ctypes.windll.user32
        self.bounds = np.array([self.api.GetSystemMetrics(i) - 1 for i in (0, 1)])

    def held(self, code):
        return bool(self.api.GetAsyncKeyState(code) & 0x8000)

    def move(self, point):
        x, y = np.rint(np.clip(point / [WIDTH, HEIGHT], 0, 1) * self.bounds).astype(int)
        self.api.SetCursorPos(int(x), int(y))

    def send(self, event):
        flags = {"click": 0x06, "right": 0x18, "scroll_down": 0x800, "scroll_up": 0x800}
        delta = {"scroll_down": -120, "scroll_up": 120}.get(event, 0)
        self.api.mouse_event(flags[event], 0, 0, delta, 0)


class LivePointer:
    """Only completed short pinches emit clicks. No system button stays held."""

    def __init__(self, output):
        self.output = output
        self.reset()

    def reset(self):
        self.ready_since = self.pending = self.last = None
        self.active = False

    def update(self, enabled, tracked, neutral, point, event, now):
        if (
            not enabled
            or not tracked
            or event == "cancel"
            or (self.last is not None and not 0 < now - self.last <= 0.30)
        ):
            self.reset()
            return
        self.last = now
        if not self.active:
            if not neutral:
                self.ready_since = None
                return
            if self.ready_since is None:
                self.ready_since = now
            if now - self.ready_since < 0.4:
                return
            self.active = True
        if event in ("down", "right_down"):
            self.pending = (event, point.copy(), now)
        if self.pending:
            start, origin, since = self.pending
            if now - since > 0.8 or np.linalg.norm(point - origin) > 18:
                self.pending = None
                return
            if event in ("up", "right_up"):
                self.pending = None
                if (start, event) in (("down", "up"), ("right_down", "right_up")):
                    self.output.move(origin)
                    self.output.send("click" if start == "down" else "right")
            return
        if event in ("scroll_down", "scroll_up"):
            self.output.send(event)
        elif neutral:
            self.output.move(point)


def run_windows(camera, tracker, detect):
    if sys.platform != "win32":
        raise RuntimeError("Ce mode demande Windows.")
    title = "GhostDesk - Windows - F8"
    output = WindowsOutput()
    pointer = LivePointer(output)
    mouse = HandMouse()
    stop, released = Event(), Event()

    # Watch the two control keys even if a frame takes a long time.
    def monitor():
        while not stop.wait(0.02):
            if output.held(0x1B):
                stop.set()
            if not output.held(0x77):
                released.set()

    watcher = Thread(target=monitor, daemon=True)
    watcher.start()
    stamp = -1
    cv2.namedWindow(title, cv2.WINDOW_AUTOSIZE)
    try:
        while not stop.is_set():
            ok, frame = camera.read()
            if not ok or frame is None:
                return
            frame = cv2.flip(frame, 1)
            h, w = frame.shape[:2]
            stamp = max(stamp + 1, int(monotonic() * 1000))
            hands = detect(tracker, frame, stamp)
            now = monotonic()
            if released.is_set():
                pointer.reset()
                mouse = HandMouse()
                released.clear()
            point, event = mouse.update(hands[0] if hands else None, now, w / h)
            if stop.is_set() or output.held(0x1B):
                break
            enabled = output.held(0x77)
            neutral = mouse.armed and mouse.candidate is None and not mouse.scrolling
            pointer.update(enabled, mouse.last is not None, neutral, point, event, now)
            status = "ACTIF" if pointer.active else "Ouvrez la main" if enabled else "ARRET"
            canvas = np.full((156, 490, 3), (34, 27, 23), np.uint8)
            for i, text in enumerate(
                (
                    "GhostDesk   /   Windows   /   " + status,
                    "Maintenir F8 + main ouverte pour activer",
                    "Relacher F8 pour suspendre. Echap : quitter",
                    "Clic gauche / droit et V. Aucun glisser.",
                )
            ):
                cv2.putText(
                    canvas,
                    text,
                    (12, 30 + 35 * i),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.54,
                    (95, 220, 185) if not i else (236, 235, 226),
                    1,
                    cv2.LINE_AA,
                )
            cv2.imshow(title, canvas)
            if cv2.waitKey(1) & 255 == 27 or cv2.getWindowProperty(title, cv2.WND_PROP_VISIBLE) < 1:
                return
    finally:
        stop.set()
        watcher.join(timeout=0.2)
