"""Align an AZERTY overlay to the desk and highlight keys under fingertips."""

import argparse
from pathlib import Path
from time import monotonic

import cv2
import numpy as np

from tap_pilot import landmarks, make_tracker


WINDOW = "GhostDesk keyboard overlay"
CORNERS = ("top left", "top right", "bottom right", "bottom left")
FINGERTIPS = (4, 8, 12, 16, 20)
BOARD = np.float32([(0, 0), (11, 0), (11, 4), (0, 4)])


def desk_transform(corners, width, height):
    points = np.asarray(corners, dtype=np.float32)
    if points.shape != (4, 2) or not cv2.isContourConvex(points):
        raise ValueError("Use four corners of a convex rectangle.")
    if cv2.contourArea(points, oriented=True) < 0.04 * width * height:
        raise ValueError("Choose a larger area, clockwise from top left.")
    tl, tr, br, bl = points
    if not (tl[0] < tr[0] and bl[0] < br[0] and tl[1] < bl[1] and tr[1] < br[1]):
        raise ValueError("Start at top left, then top right, bottom right, bottom left.")
    edges = np.roll(points, -1, axis=0) - points
    if np.min(np.linalg.norm(edges, axis=1)) < 0.05 * min(width, height):
        raise ValueError("Corners are too close together.")
    return cv2.getPerspectiveTransform(BOARD, points)


def layout():
    keys = []
    for row, (letters, offset) in enumerate(
        [("AZERTYUIOP", 0.25), ("QSDFGHJKLM", 0.65), ("WXCVBN", 1.15)]
    ):
        for col, letter in enumerate(letters):
            x = offset + col
            keys.append((letter, x, row, x + 1, row + 1))
    keys.append(("SPACE", 2.15, 3, 8.15, 4))
    return keys


def project(matrix, points):
    return cv2.perspectiveTransform(np.float32(points).reshape(1, -1, 2), matrix)[0]


class Keyboard:
    def __init__(self, corners, width, height):
        transform = desk_transform(corners, width, height)
        self.inverse = np.linalg.inv(transform)
        self.keys = layout()
        self.tiles = []
        for label, left, top, right, bottom in self.keys:
            quad = project(transform, [(left, top), (right, top), (right, bottom), (left, bottom)])
            center = np.round(project(transform, [((left + right) / 2, (top + bottom) / 2)])[0]).astype(int)
            polygon = np.round(quad).astype(np.int32)
            key_height = np.linalg.norm(quad[3] - quad[0])
            key_width = min(np.linalg.norm(quad[1] - quad[0]), np.linalg.norm(quad[2] - quad[3]))
            scale = min(0.85, key_height / 42, key_width / (24 * len(label)))
            (w, h), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, scale, 1)
            self.tiles.append((label, polygon, (int(center[0] - w / 2), int(center[1] + h / 2)), scale))

    def hovered(self, tips):
        if not tips:
            return set()
        hits = set()
        for x, y in project(self.inverse, tips):
            for label, left, top, right, bottom in self.keys:
                if left <= x < right and top <= y < bottom:
                    hits.add(label)
                    break
        return hits

    def draw(self, frame, hovered):
        overlay = frame.copy()
        for label, poly, _, _ in self.tiles:
            color = (75, 230, 190) if label in hovered else (30, 33, 36)
            cv2.fillConvexPoly(overlay, poly, color, cv2.LINE_AA)
        cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, dst=frame)
        for label, poly, origin, scale in self.tiles:
            cv2.polylines(frame, [poly], True, (215, 215, 215), 1, cv2.LINE_AA)
            cv2.putText(frame, label, origin, cv2.FONT_HERSHEY_SIMPLEX, scale, (255, 255, 255), 1, cv2.LINE_AA)


def fingertip_pixels(hands, width, height):
    return [
        (int(hand[index].x * width), int(hand[index].y * height))
        for hand in hands for index in FINGERTIPS
        if 0 <= hand[index].x < 1 and 0 <= hand[index].y < 1
    ]


def run_preview(camera, tracker):
    points = []
    board = None
    warning = ""
    size = None
    timestamp = -1
    cv2.namedWindow(WINDOW, cv2.WINDOW_AUTOSIZE)

    def click(event, x, y, flags, param):
        nonlocal board, warning
        if event != cv2.EVENT_LBUTTONDOWN or board is not None or size is None:
            return
        if not (0 <= x < size[0] and 0 <= y < size[1]):
            return
        points.append((x, y))
        warning = ""
        if len(points) == 4:
            try:
                board = Keyboard(points, *size)
            except ValueError as error:
                points.clear()
                warning = str(error)

    cv2.setMouseCallback(WINDOW, click)
    while True:
        ok, frame = camera.read()
        if not ok or frame is None:
            raise RuntimeError("Camera stopped returning images.")
        h, w = frame.shape[:2]
        factor = min(1, 1000 / w, 630 / h)
        if factor < 1:
            frame = cv2.resize(frame, None, fx=factor, fy=factor, interpolation=cv2.INTER_AREA)
        h, w = frame.shape[:2]
        if size != (w, h):
            size = (w, h)
            points.clear()
            board = None
        if board is None:
            for point in points:
                cv2.circle(frame, point, 5, (60, 220, 160), -1)
            status = f"Click corner {len(points) + 1}/4: {CORNERS[len(points)]}"
        else:
            timestamp = max(timestamp + 1, int(monotonic() * 1000))
            hands = landmarks(tracker, frame, timestamp)
            tips = fingertip_pixels(hands, w, h)
            hits = board.hovered(tips)
            board.draw(frame, hits)
            for tip in tips:
                cv2.circle(frame, tip, 4, (0, 235, 255), -1, cv2.LINE_AA)
            status = f"Hands: {len(hands)}   Fingertips in view: {len(tips)}   Hover: {' '.join(sorted(hits)) or '-'}"
        canvas = cv2.copyMakeBorder(frame, 0, 60, 0, 0, cv2.BORDER_CONSTANT, value=(25, 25, 25))
        for y, line in ((h + 22, status), (h + 46, warning or "R: reset corners     Esc: close")):
            cv2.putText(canvas, line, (8, y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (245, 245, 245), 1, cv2.LINE_AA)
        cv2.imshow(WINDOW, canvas)
        key = cv2.waitKey(1) & 0xFF
        if key == 27 or cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
            return
        if key in (ord("r"), ord("R")):
            points.clear()
            board = None
            warning = ""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera", type=int, default=0, help="Windows webcam index")
    args = parser.parse_args()
    model = Path(__file__).with_name("hand_landmarker.task")
    with make_tracker(model, num_hands=2) as tracker:
        camera = cv2.VideoCapture(args.camera)
        try:
            if not camera.isOpened():
                parser.exit(1, f"Cannot open camera {args.camera}. Close other camera previews.\n")
            run_preview(camera, tracker)
        finally:
            camera.release()
            cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
