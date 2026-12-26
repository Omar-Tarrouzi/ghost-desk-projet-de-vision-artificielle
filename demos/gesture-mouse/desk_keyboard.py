"""Tabletop AZERTY. The live detector estimates movement, not physical pressure."""

from collections import deque
from functools import lru_cache
from math import hypot
import os
from statistics import median
import subprocess
from time import monotonic

import cv2
import numpy as np

from group_keyboard import WORDS, fold
from overlay_preview import Keyboard, layout
from swipe_keyboard import text_mask
from tap_pilot import landmarks


CENTERS = {k.lower(): ((l+r)/2, (t+b)/2) for k,l,t,r,b in layout()}
WIDTH, HEIGHT, HEADER = 960, 460, 128


def edit_cost(a, b):
    """Weighted Levenshtein distance in the actual desk layout."""
    row = list(range(len(b)+1))
    for i, x in enumerate(a, 1):
        prev, row = row, [i]
        for j, y in enumerate(b, 1):
            cost = float(x != y)
            if cost and x in CENTERS and y in CENTERS:
                u, v = CENTERS[x]
                s, t = CENTERS[y]
                if hypot(u-s, v-t) <= 1.35:
                    cost = 0.55
            row.append(min(prev[j]+1, row[-1]+1, prev[j-1]+cost))
    return row[-1]


@lru_cache(maxsize=128)
def suggest(token):
    token = fold(token)
    if not token or len(token) > 32:
        return ()
    ranked = []
    for word in WORDS:
        normalized = fold(word)
        if normalized.startswith(token):
            cost = 0.06 * (len(normalized)-len(token))
        elif len(token) >= 3 and abs(len(normalized)-len(token)) <= 1:
            cost = edit_cost(token, normalized)
            if cost > 1.1:
                continue
        else:
            continue
        ranked.append((cost, word))
    return tuple(w for _, w in sorted(ranked)[:3])


class Tap:
    """Require a downstroke and rebound relative to the knuckles."""
    def __init__(self):
        self.history = deque(maxlen=3)
        self.last = self.start = self.base = self.peak = self.letter = None
        self.cooldown = 0
        self.amplitude = 0

    def update(self, key, value, now):
        if key is None or not np.isfinite(value):
            self.__init__()
            return None
        if self.last is not None and not 0 < now-self.last <= 0.25:
            self.__init__()
        self.last = now
        if now < self.cooldown:
            return None
        self.history.append((value, key))
        if len(self.history) < 3:
            return None
        y = median(v for v, _ in self.history)
        key = self.history[1][1]
        if self.start is None or now-self.start > 0.55:
            self.start, self.base, self.peak, self.letter = now, y, y, key
        if y < self.base and self.peak-self.base < 0.12:
            self.base = self.peak = y
            self.start = now
        if y >= self.peak:
            self.peak, self.letter = y, key
        self.amplitude = self.peak-self.base
        if self.amplitude >= 0.12 and self.peak-y >= 0.08:
            letter = self.letter
            self.__init__()
            self.cooldown = now+0.18
            return letter
        return None


def observe(board, hands, w, h):
    if len(hands) != 1:
        return None, None, None
    hand = hands[0]
    a, b, tip = hand[5], hand[17], hand[8]
    width = hypot((a.x-b.x)*w, (a.y-b.y)*h)
    if width < 0.04*h or not (0 <= tip.x < 1 and 0 <= tip.y < 1):
        return None, None, None
    point = (int(tip.x*w), int(tip.y*h))
    key = next(iter(board.hovered([point])), None)
    return point, key, (tip.y-(a.y+b.y)/2)*h/width


def copy_text(text):
    if not text or os.name != "nt":
        return "Texte vide ou copie Windows indisponible"
    try:
        subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                        "[Console]::InputEncoding=[Text.Encoding]::UTF8; "
                        "Set-Clipboard -Value ([Console]::In.ReadToEnd()) -ErrorAction Stop"],
                       input=text.encode("utf-8"), creationflags=subprocess.CREATE_NO_WINDOW,
                       timeout=5, check=True)
    except (OSError, subprocess.SubprocessError):
        return "Copie impossible"
    return "Copié · Ctrl+V pour coller"


def draw(frame, state, mode, status, choices):
    canvas = cv2.copyMakeBorder(frame, HEADER, 74, 0, 0, cv2.BORDER_CONSTANT, value=(34,27,23))
    def text(s, x, y, size=18, color=(240,235,226)):
        mask = text_mask(s, size)
        h,w = mask.shape
        area = canvas[y:y+h, x:x+w]
        area[mask[:area.shape[0], :area.shape[1]]] = color
    text("GhostDesk   /   Bureau", 20, 7, 21)
    text(mode, 320, 9, 18, (115,236,181))
    text(state.text[-40:]+"|", 20, 38, 26)
    for i, word in enumerate(choices):
        x = 20+i*310
        cv2.rectangle(canvas,(x,82),(x+296,118),(72,56,40),-1)
        text(f"{i+1}    {word}", x+10, 86, 19, (119,225,255))
    text(status, 20, HEADER+HEIGHT+5, 19)
    text("1–3 Corriger   Retour arrière Effacer   C Copier   R Recalibrer   Échap Retour", 20, HEADER+HEIGHT+39)
    return canvas


def run_desk(state, camera, tracker, title):
    offline = camera is None
    clicks = deque()
    def click(event, x, y, flags, data):
        if event == cv2.EVENT_LBUTTONDOWN and HEADER <= y < HEADER+HEIGHT:
            clicks.append((x, y-HEADER))
    cv2.setMouseCallback(title, click)
    corners = []
    board = None
    previous_size = None
    tap = Tap()
    automatic = False
    note = ""
    until = 0
    if offline:
        board = Keyboard([(72,70),(888,70),(928,397),(32,397)], WIDTH, HEIGHT)
    while True:
        if offline:
            frame = np.full((HEIGHT, WIDTH, 3), (62,49,37), np.uint8)
        else:
            ok, raw = camera.read()
            if not ok or raw is None:
                return "Camera indisponible"
            h,w = raw.shape[:2]
            ratio = min(WIDTH/w, HEIGHT/h)
            frame = cv2.resize(raw, (round(w*ratio), round(h*ratio)))
        now = monotonic()
        h,w = frame.shape[:2]
        if previous_size and previous_size != (w,h):
            board, tap, automatic = None, Tap(), False
            clicks.clear()
            corners.clear()
        previous_size = (w,h)
        dx,dy = (WIDTH-w)//2, (HEIGHT-h)//2
        event = active = None
        while clicks:
            x,y = clicks.popleft()
            if board is None and dx <= x < dx+w and dy <= y < dy+h:
                corners.append((x-dx,y-dy))
                if len(corners) == 4:
                    try:
                        board = Keyboard(corners,w,h)
                    except ValueError:
                        note, until = "Zone invalide. Recommencez en haut à gauche.", now+2
                        corners.clear()
            elif offline and board:
                event = next(iter(board.hovered([(x,y)])), None)
        mode = "Simulation · cliquez sur les touches" if offline else "Index · Espace pour valider · T pour changer de mode"
        if board is None:
            target = ("haut gauche","haut droit","bas droit","bas gauche")[len(corners)]
            status = f"Calibration {len(corners)+1}/4   ·   Cliquez sur le coin {target} du clavier"
            for p in corners:
                cv2.circle(frame,p,5,(95,230,180),-1)
        else:
            point = None
            status = "Essai sans caméra · tapez salit puis choisissez salut"
            if not offline:
                hands = landmarks(tracker, frame, int(now*1000))
                point, active, value = observe(board, hands, w,h)
                status = f"Index sur {active}" if active else "Placez un seul index au-dessus du clavier"
                if automatic:
                    mode = "Frappe expérimentale · T pour revenir à Espace"
                    event = tap.update(active, value, now)
                    status += f"   ·   amplitude {tap.amplitude:.2f} largeur de paume"
            board.draw(frame, {active or event})
            if point:
                cv2.circle(frame, point, 6, (70,220,255), -1)
        if event:
            state.select_key(event)
            note, until = f"Touche enregistrée · {event}", now+0.5
        choices = suggest(state.text.rsplit(" ",1)[-1])
        canvas = np.zeros((HEIGHT, WIDTH, 3), np.uint8)
        canvas[dy:dy+h, dx:dx+w] = frame
        cv2.imshow(title, draw(canvas,state,mode,note if now < until else status,choices))
        key = cv2.waitKey(15) & 255
        if key == 27 or cv2.getWindowProperty(title, cv2.WND_PROP_VISIBLE) < 1:
            return "Retour a la souris"
        if key == 32 and active and not automatic:
            state.select_key(active)
        elif key in (8,127):
            state.text = state.text[:-1]
        elif 49 <= key < 49+len(choices):
            state.text = state.text[:state.text.rfind(" ")+1]+choices[key-49]+" "
        elif key in b"tT" and board and not offline:
            automatic = not automatic
            tap = Tap()
        elif key in b"rR":
            board, tap, automatic = None, Tap(), False
            corners.clear()
        elif key in b"cC":
            note, until = copy_text(state.text), monotonic()+2
