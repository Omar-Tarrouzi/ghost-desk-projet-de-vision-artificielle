"""Interactive exercises for the standalone gesture demonstration."""

import ctypes
from functools import lru_cache, partial
import os
from time import monotonic

import cv2
import numpy as np

from gesture_learning import NAMES, POSES, PROMPTS, SAMPLES


WIDTH, HEIGHT = 960, 620
TARGET = (650, 180, 850, 280)
DROP = (630, 370, 870, 530)
SELECT_AREA = (390, 175, 930, 535)
MODES = ("Clics", "Glisser", "Defiler", "Selection")
TABS = [(20 + i * 235, 112, 240 + i * 235, 150) for i in range(4)]
FILES = [(450 + col * 160, 260 + row * 155, 540 + col * 160, 320 + row * 155)
         for row in range(2) for col in range(3)]
HELP = (
    ("Pouce + index: clic gauche", "Deux pincements: double-clic",
     "Pouce + majeur, index ecarte: clic droit"),
    ("Visez la carte, pincez pouce + index.", "Gardez le pincement et deplacez la main.",
     "Relachez dans le cadre vert."),
    ("Index + majeur droits en V.", "Annulaire et auriculaire replies.", "Maintenez le V, puis montez / descendez."),
    ("Pointez dans le fond vide du panneau.", "Pincez et etirez un rectangle.", "Relachez pour confirmer la selection."),
)


def contains(rect, point):
    x, y = point
    left, top, right, bottom = rect
    return left <= x <= right and top <= y <= bottom


def rectangle(a, b):
    return (*np.minimum(a, b), *np.maximum(a, b))


class Practice:
    def __init__(self):
        self.mode = 0
        self.card = np.array([150., 390.])
        self.original = self.card.copy()
        self.drag_offset = None
        self.click_start = None
        self.moved = False
        self.clicks = self.drops = self.double_clicks = self.right_clicks = 0
        self.scroll_offset = 0
        self.scroll_events = 0
        self.selection = set()
        self.box = None
        self.menu = None
        self.last_click = None
        self.double_interval = 0.5
        self.double_distance = 4
        if os.name == "nt":
            user32 = ctypes.windll.user32
            self.double_interval = user32.GetDoubleClickTime() / 1000
            self.double_distance = max(user32.GetSystemMetrics(36), user32.GetSystemMetrics(37))
        self.message = "Ouvrez la main, puis pointez avec l'index."

    def cancel(self):
        if self.drag_offset is not None:
            self.card = self.original.copy()
        self.drag_offset = self.click_start = self.box = None
        self.last_click = None

    def set_mode(self, mode):
        self.cancel()
        self.mode = mode
        self.menu = None
        self.message = HELP[mode][0]

    def click(self, point, now):
        if self.menu is not None:
            x, y = self.menu
            if contains((x, y, x + 200, y + 80), point):
                self.message = "Ouverture simulee" if point[1] < y + 40 else "Informations de la cible"
            self.menu = None
            return
        for index, tab in enumerate(TABS):
            if contains(tab, point):
                self.set_mode(index)
                return
        if self.mode == 0 and contains(TARGET, point):
            self.clicks += 1
            self.message = "Clic gauche reconnu"
            if (self.last_click is not None and now - self.last_click[0] <= self.double_interval
                    and np.max(np.abs(point - self.last_click[1])) <= self.double_distance):
                self.double_clicks += 1
                self.message = "DOUBLE-CLIC reconnu"
                self.last_click = None
            else:
                self.last_click = (now, point.copy())
        else:
            self.last_click = None

    def update(self, point, event, now=None):
        now = monotonic() if now is None else now
        if event == "cancel":
            self.cancel()
            self.message = "Operation annulee - ouvrez la main pour reprendre."
            return
        if event == "right_down":
            self.last_click = None
            self.message = "Clic droit en preparation"
        if event == "right_up":
            if self.mode == 0 and contains(TARGET, point):
                self.right_clicks += 1
                self.menu = np.clip(point, [390, 170], [730, 440]).astype(int)
                self.message = "Menu contextuel - pincez pouce + index pour choisir"
            return
        if event in ("scroll_up", "scroll_down"):
            self.last_click = None
            if self.mode == 2:
                delta = -1 if event == "scroll_up" else 1
                self.scroll_offset = int(np.clip(self.scroll_offset + delta, 0, 24))
                self.scroll_events += 1
                self.message = "Defilement vers le haut" if delta < 0 else "Defilement vers le bas"
            return
        if event == "down":
            self.click_start = point.copy()
            self.moved = False
            if self.menu is None and self.mode == 1 and contains((*self.card, *(self.card + [160, 90])), point):
                self.original = self.card.copy()
                self.drag_offset = point - self.card
            if self.mode == 3 and contains(SELECT_AREA, point):
                hit = next((i for i, rect in enumerate(FILES) if contains(rect, point)), None)
                if hit is None:
                    self.box = (point.copy(), point.copy())
                else:
                    self.selection = {hit}
            self.message = "Pincement maintenu"
        if self.click_start is not None:
            self.moved |= np.linalg.norm(point - self.click_start) > 15
        if self.drag_offset is not None:
            self.card = np.clip(point - self.drag_offset, [0, 155], [WIDTH - 160, HEIGHT - 90])
        if self.box is not None:
            end = np.clip(point, SELECT_AREA[:2], SELECT_AREA[2:])
            self.box = (self.box[0], end.copy())
        if event == "up":
            if self.drag_offset is not None:
                if self.moved and contains(DROP, self.card) and contains(DROP, self.card + [160, 90]):
                    self.drops += 1
                    self.message = "Depot reussi"
                else:
                    self.message = "Carte deposee"
            elif self.box is not None:
                box = rectangle(*self.box)
                self.selection = {i for i, rect in enumerate(FILES)
                                  if contains(box, ((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2))}
                self.message = f"{len(self.selection)} fichiers selectionnes (demo)"
                self.box = None
            elif self.click_start is not None and not self.moved:
                self.click(point, now)
            self.drag_offset = self.click_start = None


def write_label(canvas, text, pos, size=0.55, color=(239, 236, 230)):
    cv2.putText(canvas, text, pos, cv2.FONT_HERSHEY_SIMPLEX, size, color, 1, cv2.LINE_AA)


@lru_cache(maxsize=len(MODES))
def layout(mode):
    canvas = np.full((HEIGHT, WIDTH, 3), (34, 27, 23), dtype=np.uint8)
    label = partial(write_label, canvas)
    muted = (170, 165, 158)
    cv2.rectangle(canvas, (0, 0), (WIDTH - 1, 4), (218, 177, 83), -1)
    label("GhostDesk", (20, 43), 1.0)
    label("Souris gestuelle", (210, 42), 0.64, muted)
    for i, (name, tab) in enumerate(zip(MODES, TABS)):
        cv2.rectangle(canvas, tab[:2], tab[2:], (122, 84, 38) if i == mode else (60, 48, 40), -1)
        if i == mode:
            cv2.line(canvas, (tab[0], tab[3]), (tab[2], tab[3]), (218, 177, 83), 2)
        label(f"{i + 1}  {name}", (tab[0] + 12, tab[1] + 25), 0.6)
    cv2.rectangle(canvas, (12, 162), (355, 448), (49, 39, 32), -1)
    cv2.rectangle(canvas, (12, 539), (947, 614), (49, 39, 32), -1)
    for i, instruction in enumerate(HELP[mode]):
        label(instruction, (20, 366 + i * 23), 0.48, muted)
    return canvas


def skeleton(frame, hand):
    if hand is None:
        return
    h, w = frame.shape[:2]
    pts = np.array([(p.x*w, p.y*h) for p in hand], np.int32)
    for chain in ((0, 1, 2, 3, 4), (5, 6, 7, 8), (9, 10, 11, 12),
                  (13, 14, 15, 16), (17, 18, 19, 20), (0, 5, 9, 13, 17, 0)):
        cv2.polylines(frame, [pts[list(chain)]], False, (95, 228, 177), 1, cv2.LINE_AA)
    for i, p in enumerate(pts):
        cv2.circle(frame, p, 3 if i in (4, 8, 12) else 2, (65, 208, 255), -1, cv2.LINE_AA)


def draw_capture(capture, frame, hand, loading=False):
    canvas = np.full((HEIGHT, WIDTH, 3), (34, 27, 23), dtype=np.uint8)
    label = partial(write_label, canvas)
    step = len(capture.clips)
    stage = "Apprentissage" if step < 4 else "Test sur de nouvelles prises"
    label("GhostDesk    /    SVM", (24, 47), 0.92)
    label(f"{stage}   {step % 4 + 1}/4", (410, 46), 0.73, (153, 235, 182))
    label(PROMPTS[capture.pose], (24, 99), 0.68)
    h, w = frame.shape[:2]
    ratio = min(545 / w, 358 / h)
    video = cv2.resize(frame, None, fx=ratio, fy=ratio)
    skeleton(video, hand)
    canvas[130:130 + video.shape[0], 24:24 + video.shape[1]] = video
    for i, name in enumerate(NAMES):
        y = 130 + i*72
        color = (122, 84, 38) if i == capture.pose else (60, 48, 40)
        cv2.rectangle(canvas, (590, y), (935, y+60), color, -1)
        label(name, (610, y+39), 0.72)
    label("21 points" if hand is not None else "Montrez la main entiere", (590, 448), 0.59)
    label(f"Prise : {len(capture.frames)}/{SAMPLES} images", (590, 482), 0.59)
    cv2.rectangle(canvas, (24, 510), (935, 518), (70, 60, 50), -1)
    progress = (step + len(capture.frames) / SAMPLES) / 8
    cv2.rectangle(canvas, (24, 510), (24 + int(911 * progress), 518), (95, 228, 177), -1)
    label("Chargement du SVM en cours..." if loading else capture.message, (24, 559), 0.68)
    label("Gardez la meme main.   A : annuler   |   Echap : quitter", (24, 598), 0.54)
    return canvas


def draw(practice, point, mouse, frame, tracked, paused=False, *, hand=None,
         vector=None, model=None, pose=None, learned=False, replay=None, forecast=None, future=None):
    canvas = layout(practice.mode).copy()
    label = partial(write_label, canvas)
    h, w = frame.shape[:2]
    ratio = min(320 / w, 150 / h)
    thumb = cv2.resize(frame, None, fx=ratio, fy=ratio)
    skeleton(thumb, hand)
    canvas[170:170 + thumb.shape[0], 20:20 + thumb.shape[1]] = thumb
    accent = (95, 228, 177)
    yellow = (65, 208, 255)
    if replay is not None:
        label("SIMULATION  /  sans webcam", (500, 42), 0.72, yellow)
        label(f"{replay}    |    Regles    |    P : prediction    |    Espace : pause    |    Echap : quitter", (20, 83), 0.55)
    else:
        method = "SVM" if learned else "Regles"
        status = "A : entrainer le SVM" if model is None else f"Test : {model.hits}/4   S : sauver profil"
        label(f"{method}    /    {status}", (440, 42), 0.62, accent)
        label("1-4 Exercices   D Bureau   K Main   G Regard   A Apprendre   M Methode   P Prediction   Espace Pause   R Reset   Esc Quitter", (20, 83), 0.43)
    status_color = (170, 230, 145) if tracked else (140, 190, 255)
    label("21 points" if tracked else "Montrez une main entiere", (20, 342), 0.52, status_color)
    if vector is not None:
        label(f"Index {vector[-2]:.2f}   Majeur {vector[-1]:.2f}", (115, 342), 0.45)
    if pose is not None:
        label("SVM : " + NAMES[POSES.index(pose)], (20, 437), 0.51, accent)
    if practice.mode == 0:
        cv2.rectangle(canvas, TARGET[:2], TARGET[2:], (125, 95, 35), -1)
        label("CIBLE DE CLIC", (674, 235), 0.65)
        label(f"Gauche: {practice.clicks}   Double: {practice.double_clicks}", (410, 335), 0.65)
        label(f"Droit: {practice.right_clicks}", (410, 370), 0.65)
        label("Un double-clic compte aussi deux clics gauches.", (410, 410), 0.48)
    elif practice.mode == 1:
        cv2.rectangle(canvas, DROP[:2], DROP[2:], (100, 180, 110), 2)
        label("DEPOSEZ LA CARTE", (650, 355), 0.6)
        origin = practice.card.astype(int)
        cv2.rectangle(canvas, origin, origin + [160, 90], (180, 125, 65), -1)
        label("CARTE", tuple(origin + [42, 52]), 0.65)
        label(f"Depots reussis: {practice.drops}", (410, 250), 0.7)
    elif practice.mode == 2:
        if tracked and not paused:
            progress = 1.0 if mouse.scrolling else 0.0
            if mouse.candidate == "scroll":
                progress = min(1., (mouse.last - mouse.since) / .3)
            label(mouse.scroll_hint, (20, 478), 0.53, accent if mouse.scrolling else yellow)
            cv2.rectangle(canvas, (20, 496), (345, 505), (64, 53, 43), -1)
            cv2.rectangle(canvas, (20, 496), (20+int(325*progress),505), accent,-1)
        cv2.rectangle(canvas, (390, 170), (930, 535), (45, 39, 34), -1)
        for i in range(6):
            label(f"Document {practice.scroll_offset + i + 1:02d}", (420, 215 + 52 * i), 0.7)
        top = 185 + int(270 * practice.scroll_offset / 24)
        cv2.rectangle(canvas, (910, top), (918, top + 55), (150, 210, 160), -1)
    else:
        cv2.rectangle(canvas, SELECT_AREA[:2], SELECT_AREA[2:], (45, 39, 34), -1)
        preview = practice.selection
        if practice.box is not None:
            box = rectangle(*practice.box)
            preview = {i for i, rect in enumerate(FILES)
                       if contains(box, ((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2))}
        for i, rect in enumerate(FILES):
            color = (100, 180, 100) if i in preview else (160, 95, 40)
            cv2.rectangle(canvas, rect[:2], rect[2:], color, -1)
            label(f"Fichier {i + 1}", (rect[0] + 6, rect[1] + 36), 0.48)
        if practice.box is not None:
            rect = np.array(rectangle(*practice.box), dtype=int)
            cv2.rectangle(canvas, rect[:2], rect[2:], (140, 240, 180), 2)
    if practice.menu is not None:
        x, y = practice.menu
        cv2.rectangle(canvas, (x, y), (x + 200, y + 80), (80, 65, 45), -1)
        label("Ouvrir (demo)", (x + 10, y + 26))
        label("Informations", (x + 10, y + 65))
    state = "PAUSE" if paused else "DEFILEMENT" if mouse.scrolling else "CLIC DROIT" if mouse.right_pressed else "PINCE" if mouse.pressed else "POINTEUR"
    label(f"Etat: {state}", (20, 565), 0.7, (130, 240, 180))
    label(practice.message, (20, 600), 0.56)
    if forecast is not None:
        text = "+120 ms"
        if forecast.count:
            text += f"   Erreur : {forecast.mae:.1f} px   Immobile : {forecast.baseline_mae:.1f} px   n={forecast.count}"
        label(text, (385, 565), 0.52, yellow)
    if future is not None:
        cv2.drawMarker(canvas, tuple(future.astype(int)), yellow, cv2.MARKER_CROSS, 19, 2)
    color = (100, 255, 150) if mouse.pressed or mouse.right_pressed else (255, 235, 140)
    cv2.circle(canvas, tuple(point.astype(int)), 12, color, 3, cv2.LINE_AA)
    return canvas
