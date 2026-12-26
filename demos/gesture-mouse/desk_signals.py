"""Temporal desk gestures and guided calibration, independent of the webcam."""

import csv
from collections import deque
from datetime import datetime
from math import isfinite
from pathlib import Path
from statistics import median


class Tap:
    """Detect a completed stroke. A stationary hover does not start the timer."""

    def __init__(self, threshold=0.12):
        self.threshold = threshold
        self.cooldown = 0
        self.reset()

    def reset(self):
        self.history = deque(maxlen=3)
        self.last = self.start = self.base = self.peak = self.letter = None
        self.amplitude = 0.0

    def update(self, key, value, now):
        if key is None or value is None or not isfinite(value):
            self.reset()
            return None
        if self.last is not None and not 0 < now - self.last <= 0.25:
            self.reset()
        self.last = now
        if now < self.cooldown:
            return None
        self.history.append((value, key))
        if len(self.history) < 3:
            return None
        y = median(v for v, _ in self.history)
        key = self.history[1][1]
        if self.base is None:
            self.base = y
        if self.start is None:
            if y - self.base < self.threshold * 0.35:
                self.base = min(y, self.base + 0.15 * (y - self.base))
                return None
            self.start, self.peak, self.letter = now, y, key
        if now - self.start > 0.55:
            self.reset()
            return None
        if y > self.peak:
            self.peak, self.letter = y, key
        self.amplitude = self.peak - self.base
        if self.amplitude >= self.threshold and self.peak - y >= self.threshold * 2 / 3:
            letter = self.letter
            self.reset()
            self.cooldown = now + 0.18
            return letter
        if y <= self.base and self.amplitude < self.threshold:
            self.reset()
        return None


class Pinch:
    """Lock the last open-hand target, then confirm once on closure."""

    def __init__(self):
        self.last = self.key = self.since = self.aimed_at = None
        self.armed = False

    def update(self, key, gap, now):
        if gap is None or not isfinite(gap):
            self.__init__()
            return None
        if self.last is not None and not 0 < now - self.last <= 0.25:
            self.__init__()
        self.last = now
        if gap > 0.56:
            self.armed, self.key = bool(key), key
            self.aimed_at = now
            self.since = None
        elif self.armed and now - self.aimed_at > 0.5:
            self.__init__()
        elif gap < 0.30 and self.armed:
            if self.since is None:
                self.since = now
            if now - self.since >= 0.07:
                chosen = self.key
                self.__init__()
                return chosen
        else:
            self.since = None
        return None


def replay(clip, threshold, direction):
    detector = Tap(threshold)
    return sum(detector.update(key, direction * value, t) is not None for t, key, value in clip)


class Calibration:
    """Fit on eight prompted trials. Freeze parameters before four fresh trials."""

    LABELS = (1, 0, 0, 1, 0, 1, 1, 0, 0, 1, 1, 0)
    TRAIN = 8
    DURATION = 1.6

    def __init__(self):
        self.clips = []
        self.samples = []
        self.start = None
        self.settings = None
        self.message = "Placez l’index sur une touche, puis Espace"
        self.interruptions = 0
        self.counts = []
        self.reference = []

    @property
    def complete(self):
        return len(self.clips) == len(self.LABELS)

    @property
    def prompt(self):
        i = len(self.clips)
        if self.complete:
            return self.summary()
        phase = "Réglage" if i < self.TRAIN else "Test"
        action = "TOUCHER puis relever" if self.LABELS[i] else "SURVOLER sans contact"
        return f"{phase}  {i + 1}/12   ·   {action}"

    def begin(self, now):
        if not self.complete and self.start is None:
            self.start = now

    def feed(self, key, value, now):
        if self.start is None:
            return
        t = now - self.start
        if (
            key is None
            or value is None
            or not isfinite(value)
            or (self.samples and t - self.samples[-1][0] > 0.25)
        ):
            self.abort()
            return
        self.samples.append((t, key, value))
        self.message = f"Maintenant   ·   {max(0.0, self.DURATION - t):.1f} s"
        if t < self.DURATION:
            return
        if len(self.samples) < 10:
            self.abort()
            return
        self.clips.append(self.samples)
        self.samples = []
        self.start = None
        self.message = "Revenez au point de départ, puis Espace"
        if len(self.clips) == self.TRAIN:
            self.settings = self.fit()
        elif len(self.clips) > self.TRAIN:
            self.counts.append(replay(self.clips[-1], *self.settings))
            self.reference.append(replay(self.clips[-1], 0.12, 1))

    def abort(self):
        self.interruptions += 1
        self.start = None
        self.samples = []
        self.message = "Suivi interrompu · reprenez la même prise avec Espace"

    def fit(self):
        def rank(params):
            counts = [replay(c, *params) for c in self.clips[: self.TRAIN]]
            errors = sum(abs(n - y) for n, y in zip(counts, self.LABELS))
            false = sum(n for n, y in zip(counts, self.LABELS) if not y)
            return errors, false, abs(params[0] - 0.12)

        return min(
            ((v, s) for v in (0.06, 0.09, 0.12, 0.15, 0.18, 0.22, 0.28) for s in (1, -1)), key=rank
        )

    def validation(self):
        return self.counts.copy()

    @property
    def expected(self):
        return self.LABELS[self.TRAIN :]

    def summary(self):
        hits = sum(n == y for n, y in zip(self.counts, self.expected))
        base = sum(n == y for n, y in zip(self.reference, self.expected))
        return f"Test {hits}/4 · initial {base}/4 · seuil {self.settings[0]:.2f} · sens {self.settings[1]:+d}"

    def save(self, folder=None):
        if not self.complete:
            raise ValueError("Calibration incomplète")
        folder = folder or Path(__file__).parent / "results"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"desk-{datetime.now():%Y%m%d-%H%M%S-%f}.csv"
        with path.open("x", newline="", encoding="utf8") as f:
            out = csv.writer(f)
            out.writerow(
                (
                    "trial",
                    "phase",
                    "expected",
                    "time_s",
                    "relative_y",
                    "key_changed",
                    "threshold",
                    "direction",
                    "detected",
                    "baseline",
                    "session_interruptions",
                )
            )
            for i, clip in enumerate(self.clips):
                count = replay(clip, *self.settings)
                baseline = replay(clip, 0.12, 1)
                for t, key, y in clip:
                    out.writerow(
                        (
                            i + 1,
                            "train" if i < self.TRAIN else "test",
                            self.LABELS[i],
                            t,
                            y,
                            int(key != clip[0][1]),
                            *self.settings,
                            count,
                            baseline,
                            self.interruptions,
                        )
                    )
        return path
