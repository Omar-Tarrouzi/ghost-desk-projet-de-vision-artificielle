"""Tabletop AZERTY. The live detector estimates movement, not physical pressure."""

import os
import subprocess
from collections import deque
from functools import lru_cache
from math import hypot
from time import monotonic

import cv2
import numpy as np

from desk_signals import Calibration, Pinch, Tap
from group_keyboard import WORDS, fold
from overlay_preview import Keyboard, layout
from swipe_keyboard import text_mask
from tap_pilot import landmarks

CENTERS = {k.lower(): ((l + r) / 2, (t + b) / 2) for k, l, t, r, b in layout()}
WIDTH, HEIGHT, HEADER = 960, 460, 128
LEXICON = tuple((w, fold(w)) for w in dict.fromkeys(WORDS))


def edit_cost(a, b):
    """Weighted edit distance with adjacent swaps in the actual desk layout."""
    row = list(range(len(b) + 1))
    prev = None
    for i, x in enumerate(a, 1):
        older, prev, row = prev, row, [i]
        for j, y in enumerate(b, 1):
            cost = float(x != y)
            if cost and x in CENTERS and y in CENTERS:
                u, v = CENTERS[x]
                s, t = CENTERS[y]
                if hypot(u - s, v - t) <= 1.35:
                    cost = 0.55
            row.append(min(prev[j] + 1, row[-1] + 1, prev[j - 1] + cost))
            if i > 1 and j > 1 and a[i - 2] == y and b[j - 2] == x:
                row[-1] = min(row[-1], older[j - 2] + 0.7)
    return row[-1]


@lru_cache(maxsize=128)
def suggest(token):
    token = fold(token)
    if not token or len(token) > 32:
        return ()
    ranked = []
    for word, normalized in LEXICON:
        if normalized.startswith(token):
            cost = 0.06 * (len(normalized) - len(token))
        elif len(token) >= 3 and abs(len(normalized) - len(token)) <= 1:
            cost = edit_cost(token, normalized)
            if cost > 1.1:
                continue
        else:
            continue
        ranked.append((cost, word))
    return tuple(w for _, w in sorted(ranked)[:3])


def pixel_distance(hand, a, b, w, h):
    return hypot((hand[a].x - hand[b].x) * w, (hand[a].y - hand[b].y) * h)


def observe(board, hands, w, h):
    if len(hands) != 1:
        return None, None, None
    hand = hands[0]
    a, b, tip = hand[5], hand[17], hand[8]
    width = pixel_distance(hand, 5, 17, w, h)
    if not np.isfinite(width) or width < 0.04 * h or not (0 <= tip.x < 1 and 0 <= tip.y < 1):
        return None, None, None
    point = (int(tip.x * w), int(tip.y * h))
    key = next(iter(board.hovered([point])), None)
    return point, key, (tip.y - (a.y + b.y) / 2) * h / width


def split_hands(hands, dual):
    """Reject ambiguous assignments rather than transferring a pending stroke."""
    if not dual:
        return [hands[0] if len(hands) == 1 else None]
    slots = [None, None]
    for hand in hands:
        x = (hand[5].x + hand[17].x) / 2
        slot = int(x > 0.5)
        if abs(x - 0.5) < 0.025 or slots[slot] is not None:
            return [None, None]
        slots[slot] = hand
    return slots


class DeskControl:
    def __init__(self, dual=False):
        self.dual = dual
        self.settings = (0.12, 1)
        self.set_mode("manual")

    def set_mode(self, mode):
        self.mode = mode
        self.taps = [Tap(self.settings[0]) for _ in range(2)]
        self.pinches = [Pinch(), Pinch()]

    def process(self, board, hands, w, h, now):
        points, keys, events, signals = [], [], [], []
        for i, hand in enumerate(split_hands(hands, self.dual)):
            point, key, value = observe(board, [hand] if hand else [], w, h)
            if point is not None:
                points.append(point)
                signals.append((key, value))
            event = None
            if self.mode == "tap":
                signal = value * self.settings[1] if value is not None else None
                event = self.taps[i].update(key, signal, now)
            elif self.mode == "pinch":
                gap = None
                if point is not None:
                    gap = pixel_distance(hand, 4, 8, w, h) / pixel_distance(hand, 5, 17, w, h)
                event = self.pinches[i].update(key, gap, now)
                key = self.pinches[i].key or key
            if key:
                keys.append(key)
            if event:
                events.append(event)
        return points, keys, events, signals


def copy_text(text):
    if not text or os.name != "nt":
        return "Texte vide ou copie Windows indisponible"
    try:
        subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                (
                    "[Console]::InputEncoding=[Text.Encoding]::UTF8; "
                    "Set-Clipboard -Value ([Console]::In.ReadToEnd()) -ErrorAction Stop"
                ),
            ],
            input=text.encode("utf-8"),
            creationflags=subprocess.CREATE_NO_WINDOW,
            timeout=5,
            check=True,
        )
    except (OSError, subprocess.SubprocessError):
        return "Copie impossible"
    return "Copié · Ctrl+V pour coller"


def signal_plot(canvas, trace, threshold):
    """Fixed vertical scale, including both index signals for side-by-side trials."""
    left, top, right, bottom = 704, 43, 936, 113
    cv2.rectangle(canvas, (left, top), (right, bottom), (47, 38, 32), -1)

    def ordinate(value):
        return bottom - int(min(1.0, value / 0.36) * (bottom - top - 1))

    y = ordinate(threshold)
    for x in range(left, right, 10):
        cv2.line(canvas, (x, y), (x + 4, y), (96, 210, 242), 1)
    for i, color in enumerate(((111, 228, 167), (237, 164, 101))):
        if i and not any(values[i] for _, values in trace):
            continue
        path = [(right - int((trace[-1][0] - t) * 115), ordinate(values[i])) for t, values in trace]
        if len(path) > 1:
            cv2.polylines(canvas, [np.int32(path)], False, color, 2, cv2.LINE_AA)


def draw(frame, state, mode, status, choices, hint=None, calibration=None, plot=None):
    canvas = cv2.copyMakeBorder(frame, HEADER, 74, 0, 0, cv2.BORDER_CONSTANT, value=(34, 27, 23))

    def text(s, x, y, size=18, color=(240, 235, 226)):
        mask = text_mask(s, size)
        h, w = mask.shape
        area = canvas[y : y + h, x : x + w]
        area[mask[: area.shape[0], : area.shape[1]]] = color

    text("GhostDesk   /   Bureau", 20, 7, 21)
    text(mode, 320, 9, 18, (115, 236, 181))
    if calibration:
        text("Profil de frappe   /   8 réglages + 4 tests", 20, 40, 23)
        for i in range(len(calibration.LABELS)):
            x = 20 + i * 77
            color = (75, 58, 44)
            if i < len(calibration.clips):
                color = (112, 190, 95) if i < calibration.TRAIN else (211, 136, 52)
            elif i == len(calibration.clips):
                color = (60, 148, 210)
            cv2.rectangle(canvas, (x, 84), (x + 68, 116), color, -1)
            text(str(i + 1), x + 24, 87, 17)
    else:
        text(state.text[-(30 if plot else 40) :] + "|", 20, 38, 26)
        if plot:
            signal_plot(canvas, *plot)
        for i, word in enumerate(choices):
            step = 224 if plot else 310
            x = 20 + i * step
            cv2.rectangle(canvas, (x, 82), (x + step - 14, 118), (72, 56, 40), -1)
            text(f"{i + 1}    {word}", x + 10, 86, 16 if plot else 19, (119, 225, 255))
    text(status, 20, HEADER + HEIGHT + 5, 19)
    text(
        hint
        or "1–3 Corriger    Retour arrière Effacer    U Annuler    C Copier    R Recalibrer    Échap Retour",
        20,
        HEADER + HEIGHT + 39,
    )
    return canvas


def run_desk(state, camera, tracker, title, dual=False, desktop=None):
    offline = camera is None
    clicks = deque()
    selected = deque()

    def click(event, x, y, flags, data):
        if event == cv2.EVENT_LBUTTONDOWN and HEADER <= y < HEADER + HEIGHT:
            clicks.append((x, y - HEADER))
        elif event == cv2.EVENT_LBUTTONDOWN and 82 <= y <= 118 and not calibration:
            step = 224 if control.mode == "tap" else 310
            i, offset = divmod(x - 20, step)
            if 0 <= i < len(choices) and offset <= step - 14:
                selected.append((state.text, choices[i]))

    calibration = None
    saved = None
    choices = ()
    cv2.setMouseCallback(title, click)
    corners = []
    board = None
    previous_size = None
    control = DeskControl(dual)
    undo = deque(maxlen=40)
    trace = deque(maxlen=180)
    stamp = -1
    note = ""
    until = 0
    if offline:
        board = Keyboard([(72, 70), (888, 70), (928, 397), (32, 397)], WIDTH, HEIGHT)
    while True:
        if offline:
            frame = np.full((HEIGHT, WIDTH, 3), (62, 49, 37), np.uint8)
        else:
            ok, raw = camera.read()
            if not ok or raw is None:
                return "Camera indisponible"
            h, w = raw.shape[:2]
            ratio = min(WIDTH / w, HEIGHT / h)
            frame = cv2.resize(raw, (round(w * ratio), round(h * ratio)))
        now = monotonic()
        h, w = frame.shape[:2]
        if previous_size and previous_size != (w, h):
            board, control, calibration = None, DeskControl(dual), None
            clicks.clear()
            corners.clear()
        previous_size = (w, h)
        dx, dy = (WIDTH - w) // 2, (HEIGHT - h) // 2
        events, keys, signals = [], [], []
        hint = desktop.hint if desktop is not None else None
        while selected:
            source, word = selected.popleft()
            if source == state.text and not calibration:
                undo.append(state.text)
                state.text = source[: source.rfind(" ") + 1] + word + " "
        while clicks:
            x, y = clicks.popleft()
            if board is None and dx <= x < dx + w and dy <= y < dy + h:
                corners.append((x - dx, y - dy))
                if len(corners) == 4:
                    try:
                        board = Keyboard(corners, w, h)
                    except ValueError:
                        note, until = "Zone invalide. Recommencez en haut à gauche.", now + 2
                        corners.clear()
            elif offline and board:
                events.extend(board.hovered([(x, y)]))
        mode = (
            "Simulation · cliquez sur les touches"
            if offline
            else "Orientez la caméra vers le bureau"
        )
        if board is None:
            target = ("haut gauche", "haut droit", "bas droit", "bas gauche")[len(corners)]
            status = (
                f"Calibration {len(corners) + 1}/4   ·   Cliquez sur le coin {target} du clavier"
            )
            for p in corners:
                cv2.circle(frame, p, 5, (95, 230, 180), -1)
        else:
            points = []
            status = "Essai sans caméra · tapez salit puis choisissez salut"
            if not offline:
                stamp = max(stamp + 1, int(now * 1000))
                hands = landmarks(tracker, frame, stamp)
                points, keys, events, signals = control.process(board, hands, w, h, now)
                method = {"manual": "Espace", "tap": "Frappe", "pinch": "Pincement"}[control.mode]
                mode = (
                    "Deux index" if dual else "Index"
                ) + f" · {method}     T Frappe    P Pince    A Calibrer"
                status = "Visée · " + " / ".join(keys) if keys else "Placez l’index sur le clavier"
                if control.mode == "tap":
                    status += f"    Amplitude {max(t.amplitude for t in control.taps):.2f}    Seuil {control.settings[0]:.2f}"
                elif control.mode == "pinch":
                    status += (
                        "    Pincez puis rouvrez"
                        if any(p.armed for p in control.pinches)
                        else "    Écartez le pouce et l’index"
                    )
                if dual and control.mode == "manual" and len(keys) > 1:
                    status = "Espace : ne visez qu’une seule touche, ou passez en mode P"
                if len(events) > 1:
                    events.clear()
                    status = "Deux gestes simultanés ignorés · alternez les index"
                if calibration:
                    if not calibration.complete:
                        signal = signals[0] if len(signals) == 1 else (None, None)
                        calibration.feed(*signal, now)
                    mode = calibration.prompt
                    status = calibration.message
                    if calibration.start is None and not signals:
                        status = "Montrez une main sur le clavier"
                    hint = "Une main · restez sur la même touche · Espace pour lancer chaque prise · A Annuler"
                    if calibration.complete:
                        counts = calibration.validation()
                        expected = " ".join(map(str, calibration.expected))
                        status = f"Attendu {expected}    Détecté {' '.join(map(str, counts))}    Interruptions {calibration.interruptions}"
                        hint = "Entrée Appliquer et activer T     S Exporter CSV     A Conserver le réglage précédent"
            board.draw(frame, set(keys + events))
            if dual:
                cv2.line(frame, (w // 2, 0), (w // 2, h), (150, 150, 150), 1)
            for point in points:
                cv2.circle(frame, point, 6, (70, 220, 255), -1)
        for event in events:
            undo.append(state.text)
            state.select_key(event)
            note, until = f"Touche enregistrée · {event}", now + 0.5
        choices = suggest(state.text.rsplit(" ", 1)[-1])
        canvas = np.zeros((HEIGHT, WIDTH, 3), np.uint8)
        canvas[dy : dy + h, dx : dx + w] = frame
        plot = None
        if control.mode == "tap":
            trace.append((now, tuple(t.amplitude for t in control.taps)))
            while trace and trace[0][0] < now - 2:
                trace.popleft()
            plot = (trace, control.settings[0])
        else:
            trace.clear()
        cv2.imshow(
            title,
            draw(
                canvas,
                state,
                mode,
                note if now < until else status,
                choices,
                hint,
                calibration,
                plot,
            ),
        )
        key = cv2.waitKey(15) & 255
        if key == 27 or cv2.getWindowProperty(title, cv2.WND_PROP_VISIBLE) < 1:
            return "Retour a la souris"
        if desktop is not None:
            sent, message = desktop.poll(state.text, board is not None and calibration is None)
            if message:
                note, until = message, now + 3
            if sent:
                state.text = ""
                undo.clear()
                selected.clear()
                control.set_mode(control.mode)
        if key in b"aA" and board and not offline:
            calibration = None if calibration else Calibration()
            saved = None
            control.set_mode("manual")
            until = 0
        elif calibration:
            if key == 32 and len(signals) == 1 and signals[0][0]:
                calibration.begin(now)
            elif key == 32 and not calibration.complete:
                calibration.message = "Visez une touche avec une seule main puis appuyez sur Espace"
            elif key in (10, 13) and calibration.complete:
                control.settings = calibration.settings
                control.set_mode("tap")
                calibration = None
            elif key in b"sS" and calibration.complete:
                try:
                    saved = saved or calibration.save()
                    note = "Export · " + saved.name
                except OSError:
                    note = "Échec de l’export"
                until = now + 2
        elif key == 32 and len(keys) == 1 and control.mode == "manual":
            undo.append(state.text)
            state.select_key(keys[0])
        elif key in b"uU" and undo:
            state.text = undo.pop()
        elif key in (8, 127):
            undo.append(state.text)
            state.text = state.text[:-1]
        elif 49 <= key < 49 + len(choices):
            undo.append(state.text)
            state.text = state.text[: state.text.rfind(" ") + 1] + choices[key - 49] + " "
        elif key in b"tTpP" and board and not offline:
            target = "tap" if key in b"tT" else "pinch"
            control.set_mode("manual" if control.mode == target else target)
        elif key in b"rR":
            board, control = None, DeskControl(dual)
            corners.clear()
        elif key in b"cC":
            note, until = copy_text(state.text), monotonic() + 2
