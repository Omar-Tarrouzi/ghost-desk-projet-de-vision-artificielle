"""A keyboard-only pointer that locks its target during pinch closure."""

import math

import numpy as np


class PinchInput:
    def __init__(self, bounds):
        self.bounds = np.asarray(bounds, dtype=float)
        self.point_left = False
        self.last_frame = None
        self.pointer = None
        self.reset()

    def reset(self):
        self.ready = False
        self.closed_since = self.target = None

    def update(self, hands, now, aspect, key_at):
        if len(hands) != 1 or (self.last_frame is not None and now - self.last_frame > 0.3):
            self.reset()
            self.last_frame = self.pointer = None
            return None, None
        self.last_frame = now
        hand = hands[0]
        index = hand[8]
        thumb = hand[4]
        base, edge = hand[5], hand[17]
        palm = math.hypot((base.x - edge.x) * aspect, base.y - edge.y)
        if palm < 0.04:
            self.reset()
            self.pointer = None
            return None, None

        ratio = math.hypot((index.x - thumb.x) * aspect, index.y - thumb.y) / palm
        if ratio > 0.56:
            self.ready = True
            self.closed_since = self.target = None
            relative = np.clip((np.array([index.x, index.y]) - [0.20, 0.22]) / [0.60, 0.56], 0, 1)
            desired = self.bounds[0] + relative * (self.bounds[1] - self.bounds[0])
            if self.pointer is None:
                self.pointer = desired
            else:
                self.pointer += 0.66 * (desired - self.pointer)
        elif self.ready and ratio < 0.30:
            if self.closed_since is None:
                self.closed_since = now
                self.target = key_at(self.pointer)
            if now - self.closed_since >= 0.06:
                key = self.target
                self.reset()
                return self.pointer, key
        else:
            self.closed_since = self.target = None
        return self.pointer, None
