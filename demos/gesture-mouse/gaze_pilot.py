"""Measure calibrated webcam gaze on large targets before attempting typing."""

import argparse
from pathlib import Path
from time import monotonic

import cv2
import mediapipe as mp
import numpy as np


TITLE = "GhostDesk - Test regard"
WIDTH, HEIGHT = 960, 620
BOARD = np.array([50, 115])
SIZE = np.array([860, 440])
CALIBRATION = [(x, y) for y in (0.06, 0.35, 0.65, 0.94) for x in (0.06, 0.35, 0.65, 0.94)]
CALIBRATION.insert(0, (0.50, 0.50))
VALIDATION = [(0.20, 0.22), (0.48, 0.18), (0.78, 0.24), (0.16, 0.48), (0.54, 0.55),
              (0.84, 0.57), (0.24, 0.81), (0.42, 0.82), (0.80, 0.77)]
ORDER = (4, 0, 8, 2, 6, 1, 7, 3, 5)
ANCHORS = [(0.50, 0.14), (0.50, 0.86), (0.50, 0.50)]
TEST_START = len(CALIBRATION) + len(ANCHORS)
TARGETS = CALIBRATION + ANCHORS + [VALIDATION[i] for i in ORDER]
SETTLE_SECONDS = 0.45
MIN_CAPTURE_SECONDS = 1.55
MIN_SAMPLES = 5


def eye_features(landmarks, aspect):
    if len(landmarks) < 478:
        return None
    points = np.array([(p.x * aspect, p.y) for p in landmarks])
    offsets = []
    for a, b, top, bottom, iris in ((33, 133, 159, 145, 468), (362, 263, 386, 374, 473)):
        axis = points[b] - points[a]
        width = np.linalg.norm(axis)
        if width < 0.015 or np.linalg.norm(points[top] - points[bottom]) < 0.065 * width:
            return None
        u = axis / width
        v = np.array([-u[1], u[0]])
        delta = (points[iris] - (points[a] + points[b]) / 2) / width
        offsets.append([delta @ u, delta @ v])
    features = np.mean(offsets, axis=0)
    return features if np.all(np.isfinite(features)) else None


class GazeMap:
    def __init__(self, features):
        data = np.asarray(features)
        self.center = data.mean(axis=0)
        self.scale = data.std(axis=0)
        if min(self.scale) < 0.002:
            raise ValueError("Le mouvement mesure est trop faible. Recommencez le calibrage.")
        targets = np.asarray(CALIBRATION)
        alternatives = [(False, np.diag([0., 0.15, 0.15])),
                        (True, np.diag([0., 0.15, 0.15, 1., 1., 1.]))]
        # Choose using calibration points only, keeping the nine test targets independent.
        def fit_error(option):
            quadratic, penalty = option
            design = self.design(data, quadratic)
            influence = design @ np.linalg.solve(design.T @ design + penalty, design.T)
            residual = (influence @ targets - targets) / (1 - np.diag(influence))[:, None]
            return np.mean(np.sum((residual * SIZE) ** 2, axis=1))

        self.quadratic, penalty = min(alternatives, key=fit_error)
        design = self.design(data, self.quadratic)
        self.weights = np.linalg.solve(design.T @ design + penalty, design.T @ targets)

    def design(self, data, quadratic):
        rows = (np.atleast_2d(data) - self.center) / self.scale
        x, y = rows.T
        columns = [np.ones(len(rows)), x, y]
        if quadratic:
            columns.extend([x * x, x * y, y * y])
        return np.column_stack(columns)

    def predict(self, features):
        return (self.design(features, self.quadratic) @ self.weights)[0]


def drift_offset(predicted):
    # Require agreement at two heights per axis and limit correction to half a tile.
    shifts = np.asarray(ANCHORS) - predicted
    median = np.median(shifts, axis=0)
    consistent = (np.abs(shifts - median) <= 0.07).sum(axis=0) >= 2
    return np.where(consistent, np.clip(median, -1/6, 1/6), 0.)


def tile(point):
    if point is None or np.any(point < -0.08) or np.any(point >= 1.08):
        return None
    col, row = np.clip(np.floor(point * 3), 0, 2).astype(int)
    return int(row * 3 + col)


def summarize(predictions):
    targets = [VALIDATION[i] for i in ORDER]
    errors = np.linalg.norm((np.asarray(predictions) - targets) * SIZE, axis=1)
    correct = sum(tile(pred) == tile(np.asarray(target)) for pred, target in zip(predictions, targets))
    return correct, float(np.median(errors)), float(np.percentile(errors, 90))


def run(camera, tracker, *, window=TITLE, calibration_only=False):
    calibration, predictions, samples = [], [], []
    anchors = []
    offset = np.zeros(2)
    index = 0
    started = None
    timestamp = -1
    gaze_map = None
    smooth = None
    feedback = "Espace ou clic dans la fenetre : commencer"
    missed_tiles = []
    selected = []
    clicked = False

    def mouse_click(event, x, y, flags, userdata):
        nonlocal clicked
        if event == cv2.EVENT_LBUTTONDOWN:
            clicked = True

    cv2.namedWindow(window, cv2.WINDOW_AUTOSIZE)
    cv2.setMouseCallback(window, mouse_click)
    while True:
        ok, frame = camera.read()
        if not ok or frame is None:
            raise RuntimeError("La webcam ne fournit plus d'image.")
        now = monotonic()
        timestamp = max(timestamp + 1, int(now * 1000))
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        result = tracker.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), timestamp)
        features = eye_features(result.face_landmarks[0], frame.shape[1] / frame.shape[0]) if result.face_landmarks else None
        testing = index < len(TARGETS)
        if testing and started is not None:
            elapsed = now - started
            if features is not None and elapsed >= SETTLE_SECONDS:
                samples.append(features)
            if elapsed >= MIN_CAPTURE_SECONDS and len(samples) >= MIN_SAMPLES:
                observation = np.median(samples, axis=0)
                samples.clear()
                started = now
                if index < len(CALIBRATION):
                    calibration.append(observation)
                elif index < TEST_START:
                    anchors.append(gaze_map.predict(observation))
                    if len(anchors) == len(ANCHORS):
                        offset = drift_offset(np.asarray(anchors))
                else:
                    predictions.append(gaze_map.predict(observation))
                index += 1
                if index == len(CALIBRATION):
                    try:
                        gaze_map = GazeMap(calibration)
                    except ValueError as error:
                        index, started, feedback = 0, None, str(error)
                        calibration.clear()
                if index == len(TARGETS):
                    base, raw_med, raw_p90 = summarize(predictions)
                    corrected = np.asarray(predictions) + offset
                    hits, median, p90 = summarize(corrected)
                    print(f"Brut {base}/9, mediane {raw_med:.0f}, P90 {raw_p90:.0f} px | correction xy {offset * SIZE}")
                    for i, raw, adjusted in zip(ORDER, predictions, corrected):
                        target = np.asarray(VALIDATION[i])
                        print(f"Case {i+1} | erreur xy en px : {(raw-target)*SIZE} -> {(adjusted-target)*SIZE}")
                    feedback = f"Brut {base}/9 | Corrige {hits}/9 | Mediane {median:.0f} px | P90 {p90:.0f} px"
                    missed_tiles = sorted(tile(np.asarray(VALIDATION[i])) + 1
                                          for i, prediction in zip(ORDER, corrected)
                                          if tile(prediction) != tile(np.asarray(VALIDATION[i])))
                    print(feedback, flush=True)
                    print(f"Cases manquees : {missed_tiles or 'aucune'}", flush=True)
                    if calibration_only:
                        return gaze_map, offset, hits

        testing = index < len(TARGETS)
        if not testing and features is not None:
            prediction = gaze_map.predict(features) + offset
            smooth = prediction if smooth is None else 0.34 * prediction + 0.66 * smooth
        else:
            smooth = None
        active = tile(smooth)
        canvas = np.full((HEIGHT, WIDTH, 3), (34, 27, 22), np.uint8)

        def label(text, x, y, scale=0.58):
            cv2.putText(canvas, text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, scale, (242, 239, 230), 1, cv2.LINE_AA)

        title = "Selection par le regard"
        if index < len(CALIBRATION):
            title, stage, total = "Calibrage", index, len(CALIBRATION)
        elif index < TEST_START:
            title, stage, total = "Recentrage", index - len(CALIBRATION), len(ANCHORS)
        elif testing:
            title, stage, total = "Evaluation", index - TEST_START, len(VALIDATION)
        label(f"GhostDesk  /  {title}", 25, 38, 0.9)
        if features is not None:
            label("Yeux detectes", 25, 72)
        elif result.face_landmarks:
            label("Visage detecte. Rapprochez-vous et laissez vos yeux visibles.", 25, 72)
        else:
            label("Visage non detecte. Placez-vous face a la webcam, avec assez de lumiere.", 25, 72)
        if testing:
            label(f"{stage + 1}/{total}  |  Regardez uniquement le point jaune, tete stable.", 25, 102)
            cv2.rectangle(canvas, tuple(BOARD), tuple(BOARD + SIZE), (49, 42, 36), -1)
            target = BOARD + SIZE * TARGETS[index]
            cv2.circle(canvas, tuple(target.astype(int)), 10, (45, 215, 255), -1, cv2.LINE_AA)
            if started is None:
                label(feedback, 25, 583)
            elif now - started > 3.0 and features is None:
                label(f"En attente d'un regard lisible  |  {len(samples)}/{MIN_SAMPLES} mesures", 25, 583)
            else:
                label(f"Capture en cours  |  {min(len(samples), MIN_SAMPLES)}/{MIN_SAMPLES} mesures", 25, 583)
        else:
            label(feedback, 25, 103)
            for number in range(9):
                origin = BOARD + (SIZE * [number % 3, number // 3] / 3).astype(int)
                end = origin + (SIZE / 3).astype(int) - 5
                color = (132, 109, 53) if number == active else (65, 52, 40)
                cv2.rectangle(canvas, tuple(origin), tuple(end), color, -1)
                (width, height), _ = cv2.getTextSize(str(number + 1), cv2.FONT_HERSHEY_SIMPLEX, 1.25, 1)
                center = (origin + end) // 2
                label(str(number + 1), center[0] - width // 2, center[1] + height // 2, 1.25)
            label(f"Espace : valider la case   |   Cases choisies : {' '.join(selected[-14:])}", 25, 583)
        shortcuts = "R : recommencer  |  Echap : retour" if calibration_only else "R : recommencer  |  Echap : quitter"
        if not testing:
            shortcuts += f"   |   Cases manquees : {', '.join(map(str, missed_tiles)) or 'aucune'}"
        label(shortcuts, 25, 610, 0.48)
        cv2.imshow(window, canvas)
        key = cv2.waitKey(1) & 0xff
        if key == 27 or cv2.getWindowProperty(window, cv2.WND_PROP_VISIBLE) < 1:
            return
        if key in (ord("r"), ord("R")):
            calibration.clear()
            anchors.clear()
            offset = np.zeros(2)
            predictions.clear()
            samples.clear()
            selected.clear()
            missed_tiles.clear()
            gaze_map = None
            index, started, feedback = 0, None, "Espace ou clic dans la fenetre : commencer"
        elif key == 32 or (clicked and testing):
            if testing and started is None:
                started = monotonic()
            elif not testing and active is not None:
                selected.append(str(active + 1))
        clicked = False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--model", type=Path, default=Path(__file__).with_name("face_landmarker.task"))
    args = parser.parse_args()
    if not args.model.is_file():
        parser.error("Modèle de visage introuvable. Voir le README.")
    options = mp.tasks.vision.FaceLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(args.model)),
        running_mode=mp.tasks.vision.RunningMode.VIDEO,
        num_faces=1,
    )
    camera = cv2.VideoCapture(args.camera)
    try:
        if not camera.isOpened():
            parser.error("Caméra indisponible. Fermez les autres aperçus.")
        with mp.tasks.vision.FaceLandmarker.create_from_options(options) as tracker:
            run(camera, tracker)
    finally:
        camera.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
