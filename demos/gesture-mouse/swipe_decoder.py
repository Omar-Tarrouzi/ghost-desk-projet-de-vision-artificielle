"""Rank French words by the similarity of their AZERTY traces."""

import unicodedata

import numpy as np


KEY_SIZE = 62
KEYS = {
    letter: (120 + (column + offset) * KEY_SIZE, 264 + row * KEY_SIZE)
    for row, (letters, offset) in enumerate(
        (("azertyuiop", 0), ("qsdfghjklm", 0.25), ("wxcvbn", 0.75)),
    )
    for column, letter in enumerate(letters)
}
SAMPLES = 32
ALIGNMENT_WINDOW = 4


def fold(word):
    """Match accented variants to the same physical letter keys."""
    word = word.casefold().replace("œ", "oe").replace("æ", "ae")
    return "".join(c for c in unicodedata.normalize("NFD", word) if not unicodedata.combining(c))


def resample(points):
    """Sample by distance along the path so drawing speed does not bias the score."""
    points = np.asarray(points, dtype=float)
    lengths = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    distinct = np.r_[True, np.diff(lengths) > 0]
    positions = np.linspace(0, lengths[-1], SAMPLES)
    return np.column_stack([
        np.interp(positions, lengths[distinct], points[distinct, axis]) for axis in (0, 1)
    ])


def aligned_errors(templates, path):
    """Compare traces in order, allowing small shifts around each turn."""
    distances = np.linalg.norm(templates[:, :, None] - path[None, None, :], axis=-1)
    costs = np.full((SAMPLES + 1, SAMPLES + 1, len(templates)), np.inf)
    costs[0, 0] = 0
    for i in range(1, SAMPLES + 1):
        for j in range(max(1, i - ALIGNMENT_WINDOW), min(SAMPLES, i + ALIGNMENT_WINDOW) + 1):
            previous = np.minimum(costs[i - 1, j], costs[i, j - 1])
            costs[i, j] = distances[:, i - 1, j - 1] + np.minimum(previous, costs[i - 1, j - 1])
    return costs[-1, -1] / SAMPLES


class SwipeDecoder:
    def __init__(self, words):
        entries = []
        for word in dict.fromkeys(word.strip() for word in words if word.strip()):
            letters = fold(word)
            if len(set(letters)) >= 2 and all(c in KEYS for c in letters):
                entries.append((word, resample([KEYS[c] for c in letters])))
        if not entries:
            raise ValueError("The dictionary needs at least one word with a valid trace.")
        self.words, paths = zip(*entries)
        self.templates = np.stack(paths)

    def suggest(self, points):
        if len(points) < 2:
            return ()
        points = np.asarray(points, dtype=float)
        if not np.all(np.isfinite(points)) or np.linalg.norm(np.ptp(points, axis=0)) < 0.45 * KEY_SIZE:
            return ()
        path = resample(points)
        starts = np.linalg.norm(self.templates[:, 0] - path[0], axis=1)
        ends = np.linalg.norm(self.templates[:, -1] - path[-1], axis=1)
        eligible = np.flatnonzero((starts <= 1.25 * KEY_SIZE) & (ends <= 1.25 * KEY_SIZE))
        if not len(eligible):
            return ()
        errors = aligned_errors(self.templates[eligible], path)
        scores = errors + 0.4 * (starts[eligible] + ends[eligible])
        # Express the cutoff in key widths so obviously different paths stay unfilled.
        ranked = [i for i in np.argsort(scores, kind="stable") if scores[i] <= 1.1 * KEY_SIZE]
        return tuple(self.words[eligible[i]] for i in ranked[:3])
