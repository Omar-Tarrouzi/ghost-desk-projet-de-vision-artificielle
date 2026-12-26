"""Small, mutually exclusive gesture recognizer for the practice window."""

import math

import numpy as np

WIDTH, HEIGHT = 960, 620


def finger_extended(coords, base, joint, tip):
    """Check a straight finger and a fingertip farther from the wrist."""
    inward = coords[base] - coords[joint]
    outward = coords[tip] - coords[joint]
    length = np.linalg.norm(inward) * np.linalg.norm(outward)
    if length < 1e-6:
        return False
    straight = np.dot(inward, outward) / length < -0.65
    farther = np.linalg.norm(coords[tip] - coords[0]) > 1.1 * np.linalg.norm(
        coords[joint] - coords[0]
    )
    return bool(straight and farther)


def extensions(coords):
    return tuple(finger_extended(coords, i, i + 1, i + 3) for i in (5, 9, 13, 17))


V_POSE = (True, True, False, False)


def scroll_pose(coords):
    """Index and middle extended, ring and little finger folded."""
    return extensions(coords) == V_POSE


class HandMouse:
    def __init__(self):
        self.point = np.array([WIDTH / 2, HEIGHT / 2], dtype=float)
        self.armed = False
        self.pressed = False
        self.right_pressed = False
        self.scrolling = False
        self.since = None
        self.candidate = None
        self.last = None
        self.anchor = None
        self.scroll_y = None
        self.scroll_hint = ""

    def guide_v(self, fingers_open, extended, learned):
        if self.scrolling:
            return "V actif : descendez ou remontez"
        if self.candidate == "scroll":
            return "Gardez le V immobile"
        if not self.armed:
            return "Ouvrez les cinq doigts d'abord"
        if learned:
            return "Montrez le V appris"
        if not fingers_open:
            return "Ecartez le pouce"
        prompts = (
            "Tendez l'index",
            "Tendez le majeur",
            "Repliez l'annulaire",
            "Repliez le petit doigt",
        )
        return next(
            (msg for msg, got, want in zip(prompts, extended, V_POSE) if got != want), "Gardez le V"
        )

    def cancel(self):
        event = "cancel" if self.pressed or self.right_pressed or self.scrolling else None
        self.armed = self.pressed = self.right_pressed = self.scrolling = False
        self.since = self.candidate = self.last = self.anchor = self.scroll_y = None
        self.scroll_hint = ""
        return self.point.copy(), event

    def update(self, hand, now, aspect, *, pose=None):
        """Return pointer position and one edge or scroll step per update."""
        if hand is None or (self.last is not None and not 0 < now - self.last <= 0.3):
            return self.cancel()
        elapsed = 0.03 if self.last is None else now - self.last
        self.last = now
        coords = np.array([(p.x * aspect, p.y) for p in hand])
        scale = np.linalg.norm(coords[5] - coords[17])
        if scale < 0.04 or not np.all(np.isfinite(coords)):
            return self.cancel()
        index_gap = np.linalg.norm(coords[4] - coords[8]) / scale
        middle_gap = np.linalg.norm(coords[4] - coords[12]) / scale
        extended = ()
        if pose is None:
            fingers_open = index_gap > 0.5 and middle_gap > 0.5
            if fingers_open:
                extended = extensions(coords)
            is_scroll = extended == V_POSE
            left, right = index_gap < 0.3, middle_gap < 0.3 and index_gap > 0.5
            release_left, release_right = index_gap > 0.5, middle_gap > 0.5
        else:
            # Learned posture, same temporal controls and movement geometry.
            fingers_open, is_scroll = pose == "open", pose == "scroll"
            left, right = pose == "left", pose == "right"
            release_left, release_right = not left, not right
        self.scroll_hint = self.guide_v(fingers_open, extended, pose is not None)
        palm = np.mean([[hand[i].x, hand[i].y] for i in (0, 5, 9, 13, 17)], axis=0)
        alpha = 1 - math.exp(-elapsed / 0.06)

        if self.pressed:
            desired = self.anchor[0] + (palm - self.anchor[1]) * [WIDTH, HEIGHT] / 0.7
            self.point += alpha * (desired - self.point)
            self.point = np.clip(self.point, [0, 110], [WIDTH - 1, HEIGHT - 1])
            if release_left:
                self.pressed = False
                return self.point.copy(), "up"
            return self.point.copy(), None

        if self.right_pressed:
            if release_right:
                self.right_pressed = False
                return self.point.copy(), "right_up"
            return self.point.copy(), None

        if self.scrolling:
            if not is_scroll:
                self.scrolling = False
                self.scroll_y = None
                return self.point.copy(), None
            travel = palm[1] - self.scroll_y
            if abs(travel) >= 0.035:
                self.scroll_y += math.copysign(0.035, travel)
                return self.point.copy(), "scroll_down" if travel > 0 else "scroll_up"
            return self.point.copy(), None

        candidate = None
        if self.armed:
            if left:
                candidate = "left"
            elif right:
                candidate = "right"
            elif is_scroll:
                candidate = "scroll"
        if candidate is not None:
            if candidate != self.candidate:
                self.candidate, self.since = candidate, now
            hold = 0.3 if candidate == "scroll" else 0.1
            if now - self.since >= hold:
                self.armed = False
                self.since = self.candidate = None
                if candidate == "scroll":
                    self.scrolling, self.scroll_y = True, palm[1]
                elif candidate == "right":
                    self.right_pressed = True
                    return self.point.copy(), "right_down"
                else:
                    self.pressed = True
                    self.anchor = self.point.copy(), palm.copy()
                    return self.point.copy(), "down"
            return self.point.copy(), None

        self.since = self.candidate = None
        if fingers_open and not is_scroll:
            self.armed = True
            tip = np.array([hand[8].x, hand[8].y])
            desired = np.clip((tip - 0.15) / 0.7, 0, 1) * [WIDTH, HEIGHT]
            self.point += alpha * (desired - self.point)
        return self.point.copy(), None
