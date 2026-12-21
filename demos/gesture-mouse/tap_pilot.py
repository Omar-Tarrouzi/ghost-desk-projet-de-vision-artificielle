"""Standalone experiment for distinguishing taps from near-surface hovers."""

import argparse
import csv
from datetime import datetime
import math
import random
import statistics
from pathlib import Path
from time import monotonic

import cv2
import mediapipe as mp
import numpy as np


def motion_score(samples, total):
    """Largest down-and-up movement within a short window, in palm widths."""
    if len(samples) < 8 or len(samples) < 0.75 * total:
        return None
    if any(b[0] - a[0] > 0.20 for a, b in zip(samples, samples[1:])):
        return None
    times = [sample[0] for sample in samples[1:-1]]
    ys = [sample[1] for sample in samples]
    scale = statistics.median(sample[2] for sample in samples)
    smooth = [statistics.median(ys[i - 1:i + 2]) for i in range(1, len(ys) - 1)]
    score = 0.0
    for i, center in enumerate(smooth):
        before = [y for j, y in enumerate(smooth[:i]) if times[i] - times[j] <= 0.45]
        after = [
            smooth[j] for j in range(i + 1, len(smooth))
            if times[j] - times[i] <= 0.45
        ]
        if before and after:
            score = max(score, min(center - min(before), center - min(after)) / scale)
    return score


def calibration_threshold(calibration):
    taps = [score for label, score, _ in calibration if label == "TAP" and score is not None]
    hovers = [score for label, score, _ in calibration if label == "HOVER" and score is not None]
    return fit_threshold(taps, hovers)


def fit_threshold(taps, hovers):
    """Fit one cutoff using only tracked calibration trials."""
    if len(taps) < 3 or len(hovers) < 3:
        return None
    values = sorted(set(taps + hovers))
    candidates = [values[0]] + [(a + b) / 2 for a, b in zip(values, values[1:])]
    candidates += [math.nextafter(values[-1], math.inf)]
    return max(candidates, key=lambda t: (
        sum(s >= t for s in taps) / len(taps) + sum(s < t for s in hovers) / len(hovers),
        t,
    ))


def report(calibration, evaluation, camera_index, output_dir):
    threshold = calibration_threshold(calibration)
    if len(calibration) < 8:
        print(f"Partial calibration saved ({len(calibration)}/8). No evaluation yet.")
    elif threshold is None:
        print("Insufficient calibration. At least 3 TAP and 3 HOVER trials need tracking.")
        print("Angle the camera toward the mark, keep the whole hand visible, then retry.")
    else:
        print(f"Threshold from calibration: {threshold:.3f} palm widths")

    output_dir.mkdir(exist_ok=True, parents=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    path = output_dir / f"tap-camera-{camera_index}-{stamp}.csv"
    with path.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(("trial", "phase", "prompt", "score", "tip_y_p95_px", "threshold", "result", "camera"))
        index = 0
        for phase, trials in (("calibration", calibration), ("evaluation", evaluation)):
            for label, score, tip_y in trials:
                index += 1
                if score is None:
                    outcome = "untracked"
                elif threshold is None:
                    outcome = "uncalibrated"
                else:
                    outcome = "trigger" if score >= threshold else "no_trigger"
                writer.writerow((index, phase, label, score, tip_y, threshold, outcome, camera_index))

    for label in ("TAP", "HOVER"):
        trials = [score for kind, score, _ in evaluation if kind == label]
        if not trials:
            continue
        missed = sum(score is None for score in trials)
        if threshold is None:
            print(f"{label}: {len(trials) - missed}/{len(trials)} tracked, classification unavailable")
        else:
            triggered = sum(score is not None and score >= threshold for score in trials)
            print(f"{label}: {triggered}/{len(trials)} triggered, {missed} untracked")
    print(f"Trial scores: {path}")
    return path



def make_tracker(model, *, num_hands=1):
    options = mp.tasks.vision.HandLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(model)),
        running_mode=mp.tasks.vision.RunningMode.VIDEO,
        num_hands=num_hands,
    )
    return mp.tasks.vision.HandLandmarker.create_from_options(options)


def landmarks(tracker, frame, timestamp):
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    return tracker.detect_for_video(image, timestamp).hand_landmarks


PREP_SECONDS = 2.0
ACTION_SECONDS = 2.5


def run_trial_loop(camera, tracker, camera_index, output_dir):
    rng = random.Random(7)
    labels = ["TAP", "HOVER"] * 4
    rng.shuffle(labels)
    held_out = ["TAP", "HOVER"] * 8
    rng.shuffle(held_out)
    labels.extend(held_out)

    window = "GhostDesk tap pilot"
    start_clicked = False

    def on_mouse(event, x, y, flags, userdata):
        nonlocal start_clicked
        if event == cv2.EVENT_LBUTTONDOWN:
            start_clicked = True

    cv2.namedWindow(window, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(window, 800, 650)
    cv2.setMouseCallback(window, on_mouse)
    print("Click in the camera window once (or press Space/Enter in it) to start all 24 trials.")
    phase = "waiting"
    clock_start = phase_start = monotonic()
    timestamp = -1
    results = []
    samples = []
    frames = 0
    last_result = ""

    while len(results) < len(labels):
        ok, frame = camera.read()
        if not ok or frame is None or not frame.size:
            raise RuntimeError("Camera frame unavailable. Check the camera connection and selected index.")
        now = monotonic()
        timestamp = max(timestamp + 1, int((now - clock_start) * 1000))
        hands = landmarks(tracker, frame, timestamp)
        sample = None
        if hands:
            hand = hands[0]
            height, width = frame.shape[:2]
            tip = (int(hand[8].x * width), int(hand[8].y * height))
            palm_width = math.hypot(
                (hand[5].x - hand[17].x) * width,
                (hand[5].y - hand[17].y) * height,
            )
            cv2.circle(frame, tip, 7, (0, 255, 255), -1)
            if palm_width > 8:
                sample = (now - phase_start, tip[1], palm_width)

        elapsed = now - phase_start
        if phase == "recording":
            if elapsed < ACTION_SECONDS:
                frames += 1
                if sample is not None:
                    samples.append(sample)
            else:
                score = motion_score(samples, frames)
                tip_y = None
                if score is not None:
                    tip_y = float(np.percentile([y for _, y, _ in samples], 95))
                results.append((labels[len(results)], score, tip_y))
                last_result = "Previous trial tracked" if score is not None else "Previous trial untracked"
                if len(results) == len(labels):
                    break
                phase, phase_start, elapsed = "ready", now, 0.0
        elif phase == "ready" and elapsed >= PREP_SECONDS:
            phase, phase_start, elapsed = "recording", now, 0.0
            samples, frames = [], 0

        label = labels[len(results)]
        header = f"{len(results) + 1}/{len(labels)}  {label}"
        action = "Touch the mark, then lift" if label == "TAP" else "Lower near the mark, then lift without contact"
        if phase == "waiting":
            instruction = "CLICK here or press SPACE / ENTER to start"
        elif phase == "ready":
            instruction = f"GET READY - start in {max(1, math.ceil(PREP_SECONDS - elapsed))}s"
        else:
            instruction = f"GO - do it once!   {ACTION_SECONDS - elapsed:.1f}s left"
        hand_status = "Tracking index" if sample is not None else "Show the whole hand closer to the camera"
        lines = (header + "   |   Esc to quit", action, instruction, hand_status, last_result)
        view = cv2.copyMakeBorder(frame, 133, 0, 0, max(0, 530 - frame.shape[1]),
                                  cv2.BORDER_CONSTANT, value=(20, 20, 20))
        for i, line in enumerate(lines):
            color = (90, 255, 140) if i == 2 else (255, 255, 255)
            cv2.putText(view, line, (8, 23 + 25 * i), cv2.FONT_HERSHEY_SIMPLEX,
                        0.55, color, 1, cv2.LINE_AA)
        cv2.imshow(window, view)
        key = cv2.waitKey(1) & 0xFF
        try:
            visible = cv2.getWindowProperty(window, cv2.WND_PROP_VISIBLE) >= 1
        except cv2.error:
            visible = False
        if key == 27 or not visible:
            print(f"Pilot stopped after {len(results)}/{len(labels)} trials.")
            if results:
                return report(results[:8], results[8:], camera_index, output_dir)
            return
        if phase == "waiting" and (start_clicked or key in (32, 13, 10)):
            phase, phase_start = "ready", monotonic()
    return report(results[:8], results[8:], camera_index, output_dir)



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--smoke-test", action="store_true", help="Check scoring and inference without opening the webcam")
    args = parser.parse_args()
    model = Path(__file__).with_name("hand_landmarker.task")
    with make_tracker(model) as tracker:
        if args.smoke_test:
            blank = np.zeros((480, 640, 3), dtype=np.uint8)
            assert not landmarks(tracker, blank, 0)
            tap = [(i * 0.05, y, 100.0) for i, y in enumerate([0, 0, 2, 8, 20, 20, 8, 2, 0, 0])]
            hover = [(i * 0.05, 0.0, 100.0) for i in range(10)]
            assert motion_score(tap, 10) == 0.2
            assert motion_score(hover, 10) == 0.0
            assert motion_score(tap[:5], 10) is None
            print("Model inference, synthetic tap, synthetic hover, and tracking-loss checks passed.")
            return
        camera = cv2.VideoCapture(args.camera)
        try:
            if not camera.isOpened():
                raise RuntimeError(f"Cannot open camera {args.camera}. Close other webcam previews.")
            run_trial_loop(camera, tracker, args.camera, model.parent / "results")
        finally:
            camera.release()
            cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
