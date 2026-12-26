"""Large AZERTY groups with explicit confirmation by pinch or space."""

from pathlib import Path
from time import monotonic
import unicodedata

import cv2
import numpy as np

from pinch_typing import PinchInput
from swipe_keyboard import text_mask


GROUPS = ("AZERT", "YUIOP", "QSDFG", "HJKLM", "WXCVB", "Néè’")
WORDS = Path(__file__).with_name("words_fr.txt").read_text(encoding="utf8").splitlines()


def fold(word):
    return unicodedata.normalize("NFD", word.lower().replace("’", "'")).encode("ascii", "ignore").decode()


class GroupKeyboard:
    def __init__(self):
        self.text = ""
        self.calibration = None
        self.reset_input()

    def reset_input(self):
        self.group = self.smooth = None
        self.pinch = PinchInput(((0, 0), (1, 1)))

    def select_key(self, key):
        self.text += " " if key == "SPACE" else key.lower()
        self.group = None

    @property
    def suggestions(self):
        prefix = fold(self.text.rsplit(" ", 1)[-1])
        return [w for w in WORDS if prefix and fold(w).startswith(prefix)][:3]

    def choices(self):
        if self.group is None:
            return (*GROUPS, "Espace", "Effacer", ".")
        letters = list(GROUPS[self.group])
        return letters + [""] * (6-len(letters)) + ["Espace", "Effacer", "Retour"]

    def select(self, index):
        if index is None:
            return
        value = self.choices()[index]
        if not value:
            return
        if index < 6 and self.group is None:
            self.group = index
            return
        if index == 7:
            self.text = self.text[:-1]
        elif index != 8 or self.group is None:
            self.text += " " if index == 6 else value.lower()
        self.group = None

    def accept(self, index):
        words = self.suggestions
        if index < len(words):
            self.text = self.text[:self.text.rfind(" ")+1] + words[index] + " "
            self.group = None

    def update(self, hands, now, aspect, gaze_mode, gaze=None):
        from gaze_pilot import tile
        if gaze_mode:
            self.smooth = (None if gaze is None else gaze if self.smooth is None
                           else 0.34*gaze + 0.66*self.smooth)
            if self.smooth is None:
                self.pinch.reset()
        point, chosen = self.pinch.update(
            hands, now, aspect, lambda p: tile(self.smooth if gaze_mode else p))
        active = tile(self.smooth if gaze_mode else point)
        if active is not None and chosen is not None:
            self.select(chosen)
        return active, chosen is not None


def draw(board, active, gaze):
    from gaze_pilot import BOARD, SIZE
    canvas = np.full((620, 960, 3), (34, 27, 22), np.uint8)
    def label(s, x, y, size=20, center=False, color=(245, 240, 230)):
        mask = text_mask(s, size)
        h, w = mask.shape
        if center:
            x, y = x-w//2, y-h//2
        area = canvas[y:y+h, x:x+w]
        area[mask[:area.shape[0], :area.shape[1]]] = color

    mode = f"Regard · test {board.calibration[2]}/9" if gaze else "Main · index"
    label("GhostDesk   /   AZERTY", 48, 8, 25)
    label(mode, 392, 11, 21, color=(100, 226, 175))
    label("Groupe" if board.group is None else "Lettre", 780, 11)
    label(board.text[-42:] + "|", 50, 42, 25)
    for i, word in enumerate(board.suggestions):
        label(f"{i+1}   {word}", 50+285*i, 79, 20, color=(100, 223, 255))
    for i, value in enumerate(board.choices()):
        a = BOARD + (SIZE * [i%3, i//3] / 3).astype(int)
        b = a + (SIZE/3).astype(int) - 5
        color = (142, 106, 41) if i == active else (65, 51, 40) if i < 6 else (52, 43, 37)
        cv2.rectangle(canvas, a, b, color, -1)
        if value:
            label(value, *((a+b)//2), 35 if i < 6 else 26, True)
    hint = "Visez puis pincez ou appuyez sur Espace" if active is not None else ("Regard hors grille" if gaze else "Montrez la main ouverte")
    label(hint + "   ·   1–3 : compléter le mot", 50, 557, 19)
    label("K : main    G : regard    R : recalibrer le regard    Retour arrière : corriger    Échap : souris", 50, 587, 18)
    return canvas


def run_keyboard(board, camera, tracker, window, gaze):
    import mediapipe as mp
    from gaze_pilot import eye_features, run
    from mouse_demo import landmarks
    from contextlib import ExitStack

    with ExitStack() as stack:
        face = None
        board.reset_input()
        while True:
            if gaze and face is None:
                path = Path(__file__).with_name("face_landmarker.task")
                if not path.is_file():
                    return "Modele face_landmarker.task absent. Voir le README."
                options = mp.tasks.vision.FaceLandmarkerOptions(
                    base_options=mp.tasks.BaseOptions(model_asset_path=str(path)),
                    running_mode=mp.tasks.vision.RunningMode.VIDEO, num_faces=1)
                face = stack.enter_context(mp.tasks.vision.FaceLandmarker.create_from_options(options))
            if gaze and board.calibration is None:
                board.calibration = run(camera, face, window=window, calibration_only=True)
                if board.calibration is None:
                    return "Calibrage annule."
                cv2.setMouseCallback(window, lambda *args: None)
            ok, frame = camera.read()
            if not ok:
                return "Camera indisponible."
            now = monotonic()
            stamp = int(now*1000)
            aspect = frame.shape[1]/frame.shape[0]
            hands = landmarks(tracker, cv2.flip(frame, 1), stamp)
            prediction = None
            if gaze:
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                faces = face.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), stamp).face_landmarks
                vector = eye_features(faces[0], aspect) if faces else None
                if vector is not None:
                    model, offset, _ = board.calibration
                    prediction = model.predict(vector) + offset
            active, confirmed = board.update(hands, now, aspect, gaze, prediction)
            cv2.imshow(window, draw(board, active, gaze))
            key = cv2.waitKey(1) & 255
            if key == 27 or cv2.getWindowProperty(window, cv2.WND_PROP_VISIBLE) < 1:
                return "Retour a la souris. Ouvrez la main."
            if key in b"kKgGrR":
                gaze = key not in b"kK"
                if key in b"rR":
                    board.calibration = None
                board.reset_input()
            elif not confirmed and key in (32, 8, 127, 49, 50, 51):
                board.pinch.reset()
                if key == 32:
                    board.select(active)
                elif key in (8, 127):
                    board.select(8 if board.group is not None else 7)
                else:
                    board.accept(key-49)
