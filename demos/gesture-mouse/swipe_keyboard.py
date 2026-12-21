"""Try an AZERTY word trace using a mouse or a webcam."""

import argparse
from functools import lru_cache
from pathlib import Path
from time import monotonic

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from mouse_gestures import HEIGHT, WIDTH, HandMouse
from pinch_typing import PinchInput
from swipe_decoder import KEY_SIZE, KEYS, SwipeDecoder
from two_hand_input import TwoHandInput


TITLE = "GhostDesk - Clavier AZERTY"
ROOT = Path(__file__).resolve().parent
CHOICES = [(90 + i * 260, 140, 330 + i * 260, 198) for i in range(3)]
KEY_RECTS = {
    key: (int(x - 28), y - 27, int(x + 28), y + 27)
    for key, (x, y) in KEYS.items()
}
DIRECT_KEYS = {**KEY_RECTS, "’": (92, 420, 148, 465), "é": (154, 420, 210, 465),
               "è": (216, 420, 272, 465), " ": (278, 420, 540, 465),
               "⌫": (547, 420, 675, 465)}
KEYBOARD_BOUNDS = (
    (min(r[0] for r in DIRECT_KEYS.values()), min(r[1] for r in DIRECT_KEYS.values())),
    (max(r[2] for r in DIRECT_KEYS.values()), max(r[3] for r in DIRECT_KEYS.values())),
)


def direct_key_at(point):
    return next((key for key, rect in DIRECT_KEYS.items() if inside(point, rect)), None)


def inside(point, rect):
    x, y = point
    left, top, right, bottom = rect
    return left <= x <= right and top <= y <= bottom


class Keyboard:
    def __init__(self, decoder):
        self.decoder = decoder
        self.text = ""
        self.suggestions = ()
        self.path = []
        self.source = None
        self.pressed_choice = None
        self.message = "Un mot par trace. Pour « je suis », tracez JE puis SUIS."

    def start(self, point, source):
        if self.source is not None:
            return
        point = tuple(point)
        choice = next((i for i, rect in enumerate(CHOICES) if inside(point, rect)), None)
        key = any(inside(point, rect) for rect in KEY_RECTS.values())
        if not key and (choice is None or choice >= len(self.suggestions)):
            return
        self.source = source
        self.pressed_choice = choice
        self.path = [point] if key else []

    def move(self, point, source):
        if self.source == source and self.path:
            point = tuple(point)
            if self.path[-1] != point:
                self.path.append(point)

    def finish(self, point, source):
        if source != self.source:
            return
        self.move(point, source)
        if self.pressed_choice is not None:
            if inside(point, CHOICES[self.pressed_choice]):
                self.accept(self.pressed_choice)
        else:
            self.suggestions = self.decoder.suggest(self.path)
            if self.suggestions:
                self.message = "Choisissez un mot, puis tracez le suivant."
            else:
                key = next((key for key, rect in KEY_RECTS.items()
                            if all(inside(p, rect) for p in self.path)), None)
                if key is not None:
                    self.text += key
                    self.message = "Lettre ajoutee."
                else:
                    self.message = "Aucun mot assez proche. Retracez-le ou saisissez-le lettre par lettre."
        self.source = None
        self.pressed_choice = None

    def cancel(self):
        self.path.clear()
        self.source = self.pressed_choice = None
        self.message = "Trace annulee."

    def accept(self, index):
        if index < len(self.suggestions):
            if self.text and not self.text.endswith(" "):
                self.text += " "
            self.text += self.suggestions[index] + " "
            self.suggestions = ()
            self.path.clear()
            self.message = "Mot ajoute."

    def type_key(self, key):
        self.text = self.text[:-1] if key == "⌫" else self.text + key
        self.suggestions = ()
        self.message = "Caractère effacé." if key == "⌫" else f"Touche : {key.strip() or 'Espace'}"


@lru_cache(maxsize=3)
def font(size):
    try:
        return ImageFont.truetype("segoeui.ttf", size)
    except OSError:
        return ImageFont.load_default(size)


@lru_cache(maxsize=128)
def text_mask(text, size):
    face = font(size)
    _, _, right, bottom = face.getbbox(text)
    mask = Image.new("L", (max(1, right), max(1, bottom)))
    ImageDraw.Draw(mask).text((0, 0), text, font=face, fill=255)
    return np.asarray(mask) > 100


def draw(state, pointer, camera_mode, tracked, direct_input=None):
    frame = np.full((HEIGHT, WIDTH, 3), (29, 23, 20), dtype=np.uint8)

    def label(text, x, y, size=19, color=(245, 240, 228)):
        mask = text_mask(text, size)
        h, w = mask.shape
        region = frame[y:min(y + h, HEIGHT), x:min(x + w, WIDTH)]
        region[mask[:region.shape[0], :region.shape[1]]] = color

    label("GhostDesk  /  Clavier AZERTY", 35, 17, 30)
    if isinstance(direct_input, PinchInput):
        label("Une main  ·  Visez avec l’index, pincez avec le pouce, puis relâchez.", 35, 60)
    elif direct_input is not None:
        side = "gauche" if direct_input.point_left else "droite"
        label(f"Deux mains  ·  Pointez à {side} de l’image. Fermez l’autre main pour valider.", 35, 60)
    elif camera_mode:
        label("Caméra  ·  Pincez et glissez ou utilisez Espace pour démarrer / finir", 35, 60)
    else:
        label("Souris  ·  Maintenez le bouton gauche, traversez les lettres, puis relâchez", 35, 60)
    cv2.rectangle(frame, (35, 94), (923, 130), (52, 43, 36), -1)
    label(state.text[-72:] or "Votre texte apparaît ici", 48, 98, 21)
    if direct_input is None:
        for index, rect in enumerate(CHOICES):
            cv2.rectangle(frame, rect[:2], rect[2:], (100, 78, 36), -1)
            word = state.suggestions[index] if index < len(state.suggestions) else "—"
            label(f"{index + 1}   {word}", rect[0] + 15, rect[1] + 11, 25)
    elif isinstance(direct_input, PinchInput):
        label("Le curseur reste dans le clavier et se fige pendant le pincement.", 35, 150)
        label("Rouvrez les doigts pour viser la touche suivante.", 35, 181)
        lo, hi = KEYBOARD_BOUNDS
        cv2.rectangle(frame, (lo[0] - 5, lo[1] - 5), (hi[0] + 5, hi[1] + 5), (94, 82, 68), 1)
    else:
        label("Présentez une main de chaque côté de la caméra.", 35, 150)
        label("Main de validation : rapprochez pouce, index et majeur. Rouvrez entre deux lettres.", 35, 181)
    keys = DIRECT_KEYS if direct_input is not None else KEY_RECTS
    for key, rect in keys.items():
        color = (132, 100, 43) if pointer is not None and inside(pointer, rect) else (66, 52, 44)
        cv2.rectangle(frame, rect[:2], rect[2:], color, -1)
        label({" ": "ESPACE", "⌫": "EFFACER"}.get(key, key.upper()), rect[0] + 12, rect[1] + 7, 23)
    if len(state.path) > 1:
        cv2.polylines(frame, [np.asarray(state.path, dtype=np.int32)], False, (255, 194, 104), 2, cv2.LINE_AA)
    if pointer is not None and (tracked or not camera_mode):
        cv2.circle(frame, tuple(map(int, pointer)), 8, (255, 207, 101), 2, cv2.LINE_AA)
    if direct_input is not None:
        if isinstance(direct_input, PinchInput):
            status = state.message if tracked else "Montrez une main à la caméra."
            hint = "Prêt à pincer" if direct_input.ready else "Séparez le pouce et l’index"
        else:
            status = "Montrez les deux mains, chacune de son côté." if not tracked else state.message
            hint = "Validation prête" if direct_input.ready else "Ouvrez la main de validation"
        label(hint, 35, 532)
        label("Échap : quitter", 35, 563)
        label(status, 35, 485, 22)
        return frame
    status = "Main hors champ" if camera_mode and not tracked else state.message
    label(status, 35, 475, 22)
    label("1–3 : choisir    Entrée : premier mot    Retour arrière : effacer    Échap : quitter", 35, 525)
    if camera_mode:
        label("Présentez une main ouverte pour reprendre le suivi.", 35, 560)
    return frame


def run(keyboard, camera=None, tracker=None, direct_input=None):
    pointer = (0, 0)
    hand_mouse = HandMouse() if camera is not None else None
    tracked = False
    timestamp = -1

    def mouse_event(event, x, y, flags, userdata):
        nonlocal pointer
        if camera is None:
            pointer = (x, y)
        if direct_input is not None:
            return
        if event == cv2.EVENT_LBUTTONDOWN:
            keyboard.start((x, y), "mouse")
        elif event == cv2.EVENT_LBUTTONUP:
            keyboard.finish((x, y), "mouse")
        elif event == cv2.EVENT_MOUSEMOVE:
            if flags & cv2.EVENT_FLAG_LBUTTON:
                keyboard.move((x, y), "mouse")
            elif keyboard.source == "mouse":
                keyboard.cancel()

    title = TITLE
    if isinstance(direct_input, PinchInput):
        title += " - Pincement"
    elif direct_input is not None:
        title += " - Deux mains"
    cv2.namedWindow(title, cv2.WINDOW_AUTOSIZE)
    cv2.setMouseCallback(title, mouse_event)
    while True:
        if camera is not None:
            from mouse_demo import landmarks

            ok, frame = camera.read()
            if not ok or frame is None or not frame.size:
                raise RuntimeError("La caméra ne renvoie plus d’image.")
            now = monotonic()
            timestamp = max(timestamp + 1, int(now * 1000))
            hands = landmarks(tracker, cv2.flip(frame, 1), timestamp)
            aspect = frame.shape[1] / frame.shape[0]
            if direct_input is not None:
                pointer, selected = direct_input.update(hands, now, aspect, direct_key_at)
                tracked = pointer is not None
                if selected is not None:
                    keyboard.type_key(selected)
            else:
                tracked = bool(hands)
                pointer, event = hand_mouse.update(hands[0] if tracked else None, now, aspect)
                if (not tracked or event == "cancel") and keyboard.source in ("pinch", "space"):
                    keyboard.cancel()
                elif event == "down":
                    keyboard.start(pointer, "pinch")
                elif event == "up":
                    keyboard.finish(pointer, "pinch")
                if tracked:
                    keyboard.move(pointer, "pinch")
                    keyboard.move(pointer, "space")
        cv2.imshow(title, draw(keyboard, pointer, camera is not None, tracked, direct_input))
        key = cv2.waitKey(15) & 0xff
        if key == 27 or cv2.getWindowProperty(title, cv2.WND_PROP_VISIBLE) < 1:
            return
        if ord("1") <= key <= ord("3") and keyboard.source is None:
            keyboard.accept(key - ord("1"))
        elif key in (10, 13) and keyboard.source is None:
            keyboard.accept(0)
        elif key in (8, 127):
            keyboard.cancel()
            keyboard.text = keyboard.text[:-1]
            keyboard.suggestions = ()
        elif key == 32 and camera is not None and tracked and direct_input is None:
            if keyboard.source == "space":
                keyboard.finish(pointer, "space")
            elif not hand_mouse.pressed:
                keyboard.start(pointer, "space")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera", type=int, help="Camera ID; omit for mouse input")
    parser.add_argument("--model", type=Path, default=ROOT / "hand_landmarker.task")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--two-hands", action="store_true", help="Point with one hand and confirm with the other")
    modes.add_argument("--pinch-keys", action="store_true", help="Point and pinch with one hand to type each key")
    parser.add_argument("--point-left", action="store_true", help="Point from the left side of the mirrored image")
    args = parser.parse_args()
    if (args.two_hands or args.pinch_keys) and args.camera is None:
        parser.error("La saisie directe requiert --camera.")
    keyboard = Keyboard(SwipeDecoder((ROOT / "words_fr.txt").read_text(encoding="utf-8").splitlines()))
    if args.two_hands:
        keyboard.message = "Visez une lettre, puis fermez brièvement l’autre main."
    elif args.pinch_keys:
        keyboard.message = "Placez le curseur sur une touche et pincez brièvement."
    camera = None
    try:
        if args.camera is None:
            run(keyboard)
        else:
            from mouse_demo import make_tracker

            if not args.model.is_file():
                parser.error("Modèle introuvable. Voir le README pour le télécharger.")
            camera = cv2.VideoCapture(args.camera)
            if not camera.isOpened():
                parser.error(f"Impossible d’ouvrir la caméra {args.camera}.")
            direct_input = None
            if args.two_hands:
                direct_input = TwoHandInput(args.point_left)
            elif args.pinch_keys:
                direct_input = PinchInput(KEYBOARD_BOUNDS)
            with make_tracker(args.model, num_hands=2 if args.two_hands else 1) as tracker:
                run(keyboard, camera, tracker, direct_input)
    finally:
        if camera is not None:
            camera.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
