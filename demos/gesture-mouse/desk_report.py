"""Compare calibrated and default stroke counts on held-out trials only."""

import argparse
import csv
from pathlib import Path

from desk_signals import Calibration


def load_session(path):
    rows = {}
    with path.open(encoding="utf8", newline="") as source:
        for row in csv.DictReader(source):
            if row["phase"] != "test":
                continue
            i = int(row["trial"])
            observation = tuple(
                int(row[k]) for k in ("expected", "baseline", "detected", "session_interruptions")
            )
            if min(observation) < 0 or rows.setdefault(i, observation) != observation:
                raise ValueError(f"{path.name} : données incohérentes à la prise {i}")
    indices = range(Calibration.TRAIN + 1, len(Calibration.LABELS) + 1)
    if set(rows) != set(indices) or any(rows[i][0] != Calibration.LABELS[i - 1] for i in indices):
        raise ValueError(f"{path.name} : validation absente ou incomplète")
    return list(rows.values())


def metrics(trials, column):
    tp = fp = fn = tn = exact = extras = 0
    for row in trials:
        truth, count = row[0], row[column]
        exact += count == truth
        extras += max(0, count - 1)
        if truth:
            tp += count > 0
            fn += count == 0
        else:
            fp += count > 0
            tn += count == 0

    def rate(n, d):
        return f"{n / d:.1%}" if d else "n.d."

    return [
        f"{exact}/{len(trials)}",
        tp,
        fp,
        fn,
        tn,
        extras,
        rate(tp, tp + fp),
        rate(tp, tp + fn),
        rate(2 * tp, 2 * tp + fp + fn),
    ]


def report(paths):
    sessions = [load_session(path) for path in paths]
    trials = [row for session in sessions for row in session]
    lines = [
        "# GhostDesk — Évaluation des frappes",
        "",
        (
            f"{len(paths)} session(s), {len(trials)} prises de test terminées. "
            f"Interruptions pendant le réglage et le test : {sum(s[0][3] for s in sessions)}."
        ),
        "",
        "| Méthode | Comptes exacts | VP | FP | FN | VN | Doublons | Précision | Rappel | F1 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for column, name in ((1, "Seuil fixe"), (2, "Personnalisé")):
        lines.append("| " + " | ".join(map(str, [name, *metrics(trials, column)])) + " |")
    lines += [
        "",
        (
            "Chaque prise est comptée une fois. Le test binaire considère toute émission comme positive. "
            "Deux émissions pour une frappe donnent un vrai positif, un doublon et un compte incorrect. "
            "La référence est la consigne. Ces résultats ne mesurent pas la lettre choisie ni la vitesse de saisie."
        ),
        "",
        "## Sessions",
        "",
    ]
    lines.extend(f"- {path.name}" for path in paths)
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="*", type=Path)
    args = parser.parse_args()
    folder = Path(__file__).parent / "results"
    paths = sorted({p.resolve() for p in (args.files or folder.glob("desk-*.csv"))})
    if not paths:
        parser.error(
            "Aucune session. Terminez les 12 prises en mode A du bureau puis appuyez sur S."
        )
    try:
        content = report(paths)
        folder.mkdir(exist_ok=True)
        destination = folder / "bilan-frappes.md"
        destination.write_text(content, encoding="utf8")
    except (KeyError, OSError, ValueError) as error:
        parser.error(str(error))
    print(destination)


if __name__ == "__main__":
    main()
