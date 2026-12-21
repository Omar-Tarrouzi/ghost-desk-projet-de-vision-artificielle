"""Synthetic 21-point hands for a repeatable walkthrough without a camera."""

from typing import NamedTuple

import numpy as np

from mouse_gestures import HEIGHT, WIDTH


class Point(NamedTuple):
    x: float
    y: float


# Pixel offsets from the extended index tip in a 640 x 480 image.
# The wrist and knuckles stay fixed as the fingers bend.
OPEN = np.array([
    (26, 131),
    (0, 110), (-18, 92), (-32, 73), (-43, 57),
    (7, 63), (4, 36), (2, 16), (0, 0),
    (27, 59), (28, 27), (29, 6), (30, -11),
    (46, 62), (50, 32), (53, 13), (55, -2),
    (62, 70), (70, 50), (75, 36), (79, 25),
], dtype=float)
PINCH = OPEN.copy()
PINCH[1:5] = [(-1, 104), (-14, 65), (-8, 31), (1, 11)]
PINCH[6:9] = [(-3, 36), (-4, 15), (3, 8)]
VICTORY = OPEN.copy()
VICTORY[6:9] = [(-1, 37), (-7, 18), (-12, 3)]
VICTORY[10:13] = [(34, 28), (39, 8), (43, -8)]
VICTORY[14:17] = [(49, 48), (48, 65), (44, 77)]
VICTORY[18:21] = [(67, 60), (66, 74), (60, 83)]


def replay_frames():
    """Yield (exercise, landmarks, caption) at 30 Hz. All actions come from HandMouse."""
    # Each step gives its duration in frames, the destination of the open
    # index on the canvas and the final hand shape. Repeated steps hold still.
    scenes = (
        (
            (36, (480, 310), OPEN, "Main ouverte"),
            (36, (750, 230), OPEN, "Viser la cible"),
            (12, (750, 230), OPEN, "Viser la cible"),
            (12, (750, 230), PINCH, "Pouce + index"),
            (18, (750, 230), PINCH, "Pouce + index"),
            (12, (750, 230), OPEN, "Relacher"),
            (45, (750, 230), OPEN, "Clic gauche"),
        ),
        (
            (39, (230, 435), OPEN, "Viser la carte"),
            (12, (230, 435), OPEN, "Viser la carte"),
            (12, (230, 435), PINCH, "Pincer"),
            (18, (230, 435), PINCH, "Maintenir"),
            (69, (750, 450), PINCH, "Glisser"),
            (12, (750, 450), PINCH, "Maintenir"),
            (12, (750, 450), OPEN, "Relacher"),
            (45, (750, 450), OPEN, "Depot"),
        ),
        (
            (36, (530, 200), OPEN, "Main ouverte"),
            (12, (530, 200), VICTORY, "Former un V"),
            (24, (530, 200), VICTORY, "Maintenir le V"),
            (60, (530, 438), VICTORY, "Descendre"),
            (18, (530, 438), VICTORY, "Maintenir le V"),
            (39, (530, 330), VICTORY, "Remonter"),
            (12, (530, 330), OPEN, "Ouvrir la main"),
            (30, (530, 330), OPEN, "Fin du geste"),
        ),
        (
            (36, (423, 220), OPEN, "Viser le fond"),
            (12, (423, 220), OPEN, "Viser le fond"),
            (12, (423, 220), PINCH, "Pincer"),
            (18, (423, 220), PINCH, "Maintenir"),
            (66, (729, 482), PINCH, "Etirer le cadre"),
            (15, (729, 482), PINCH, "Maintenir"),
            (12, (729, 482), OPEN, "Relacher"),
            (60, (729, 482), OPEN, "Selection"),
        ),
    )
    for mode, steps in enumerate(scenes):
        previous = 0.5 + OPEN / (640, 480)
        for count, destination, pose, caption in steps:
            tip = 0.15 + 0.7 * np.asarray(destination) / (WIDTH, HEIGHT)
            target = tip + pose / (640, 480)
            for i in range(1, count + 1):
                t = i / count
                points = previous + t * t * (3 - 2 * t) * (target - previous)
                yield mode, [Point(x, y) for x, y in points], caption
            previous = target
