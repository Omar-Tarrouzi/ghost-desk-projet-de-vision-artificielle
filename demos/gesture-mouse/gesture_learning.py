"""Personal gesture classification. Labels come from prompts, never from the rules."""

from pathlib import Path

import numpy as np

POSES = ("open", "left", "right", "scroll")
NAMES = ("Paume ouverte", "Pince index", "Pince majeur", "V")
PROMPTS = (
    "Ouvrez la main et ecartez les doigts.",
    "Joignez le pouce et l'index. Gardez les autres doigts tendus.",
    "Joignez le pouce et le majeur. Gardez l'index tendu.",
    "Index et majeur en V, pouce a part, deux autres doigts replies.",
)
ORDER = (0, 1, 2, 3, 1, 3, 0, 2)
SAMPLES = 12
PROFILE = Path(__file__).parent / "results" / "gestures.npz"


def features(hand, aspect):
    """42 numbers in wrist-relative units of palm width, plus two pinch ratios."""
    if hand is None or len(hand) != 21:
        return None
    xy = np.array([(p.x * aspect, p.y) for p in hand])
    width = np.linalg.norm(xy[5] - xy[17])
    if not np.isfinite(xy).all() or width < 0.04:
        return None
    xy = (xy - xy[0]) / width
    gaps = np.linalg.norm(xy[[8, 12]] - xy[4], axis=1)
    return np.concatenate((xy.ravel(), gaps))


class GestureModel:
    def __init__(self, clips):
        from sklearn.svm import SVC

        self.clips = np.asarray(clips, dtype=float)
        if self.clips.shape != (8, SAMPLES, 44) or not np.isfinite(self.clips).all():
            raise ValueError("Profil invalide")
        self.svm = SVC(kernel="rbf", C=10, gamma="scale")
        self.svm.fit(self.clips[:4].reshape(-1, 44), np.repeat(ORDER[:4], SAMPLES))
        # Score one vote per fresh gesture, not twelve independent trials.
        self.confusion = np.zeros((4, 4), dtype=int)
        for truth, clip in zip(ORDER[4:], self.clips[4:]):
            votes = np.bincount(self.svm.predict(clip), minlength=4)
            self.confusion[truth, votes.argmax()] += 1
        self.hits = int(self.confusion.trace())

    def predict(self, vector):
        return None if vector is None else POSES[self.svm.predict([vector])[0]]

    def save(self, path=PROFILE):
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(path, clips=self.clips)

    @classmethod
    def load(cls, path=PROFILE):
        with np.load(path, allow_pickle=False) as data:
            return cls(data["clips"])


class GuidedCapture:
    """One explicitly triggered clip per prompt. Abort interrupted takes."""

    def __init__(self):
        self.clips = []
        self.frames = []
        self.last = None
        self.recording = False
        self.message = "Prenez la pose puis appuyez sur Espace."

    @property
    def pose(self):
        return ORDER[len(self.clips)]

    def start(self):
        if not self.recording:
            self.recording = True
            self.message = "Gardez la pose..."

    def update(self, vector, now):
        if not self.recording:
            return None
        if vector is None or (self.last is not None and now - self.last > 0.4):
            self.frames.clear()
            self.last = None
            self.recording = False
            self.message = "Suivi perdu. Reprenez la pose puis Espace."
            return None
        self.frames.append(vector)
        self.last = now
        if len(self.frames) == SAMPLES:
            self.clips.append(np.array(self.frames))
            self.frames.clear()
            self.last = None
            self.recording = False
            self.message = "Changez de pose puis appuyez sur Espace."
            if len(self.clips) == len(ORDER):
                return GestureModel(self.clips)
        return None
