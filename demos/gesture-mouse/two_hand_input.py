"""Separate pointing from confirming a key with the other hand."""

import math

import numpy as np

from mouse_gestures import HEIGHT, WIDTH


class TwoHandInput:
    def __init__(self, point_left=False):
        self.point_left = point_left
        self.pointer = None
        self.last_frame = None
        self.reset()

    def reset(self):
        self.ready = False
        self.open_since = self.closed_since = self.target = None

    def update(self, hands, now, aspect, key_at):
        # Roles follow fixed sides in the mirrored view. Ambiguous roles disarm.
        left = [hand for hand in hands if hand[0].x < 0.46]
        right = [hand for hand in hands if hand[0].x > 0.54]
        gap = self.last_frame is not None and now - self.last_frame > 0.3
        self.last_frame = now
        if gap or len(left) != 1 or len(right) != 1:
            self.reset()
            self.pointer = None
            return None, None

        pointing, confirming = (left[0], right[0]) if self.point_left else (right[0], left[0])
        index = pointing[8]
        x_start = 0.08 if self.point_left else 0.53
        position = np.clip([(index.x - x_start) / 0.39, (index.y - 0.16) / 0.68], 0, 1)
        position *= [WIDTH - 1, HEIGHT - 1]
        if self.pointer is None:
            self.pointer = position
        else:
            self.pointer += 0.58 * (position - self.pointer)
        key = key_at(self.pointer)

        def distance(a, b):
            return math.hypot((confirming[a].x - confirming[b].x) * aspect,
                              confirming[a].y - confirming[b].y)

        palm = distance(5, 17)
        if palm < 0.04:
            self.reset()
            return self.pointer, None
        fingers = (distance(4, 8) / palm, distance(4, 12) / palm)
        if min(fingers) > 0.55:
            if self.open_since is None:
                self.open_since = now
            if now - self.open_since >= 0.06:
                self.ready = True
        else:
            self.open_since = None

        if max(fingers) >= 0.32:
            self.closed_since = self.target = None
        elif self.ready:
            if self.closed_since is None:
                self.closed_since, self.target = now, key
            if now - self.closed_since >= 0.06:
                selected = key if key == self.target else None
                self.reset()
                return self.pointer, selected
        return self.pointer, None
