from __future__ import annotations

import argparse
import csv
from collections import Counter
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.services.model_features import FEATURE_COLUMNS


def train_model(features_csv: Path, output: Path) -> dict:
    from joblib import dump
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.metrics import classification_report
    from sklearn.model_selection import train_test_split

    rows = []
    labels = []
    with features_csv.open("r", encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source)
        for row in reader:
            rows.append([float(row[column]) for column in FEATURE_COLUMNS])
            labels.append(row["broad_genre"])

    if len(set(labels)) < 2:
        raise ValueError("Need at least two broad genre classes to train.")
    if len(rows) < 20:
        raise ValueError("Need at least 20 feature rows to train a useful starter model.")

    stratify = labels if min(Counter(labels).values()) >= 2 else None
    x_train, x_test, y_train, y_test = train_test_split(
        rows,
        labels,
        test_size=0.2,
        random_state=42,
        stratify=stratify,
    )

    model = RandomForestClassifier(
        n_estimators=240,
        random_state=42,
        class_weight="balanced_subsample",
        n_jobs=-1,
        min_samples_leaf=2,
    )
    model.fit(x_train, y_train)
    accuracy = model.score(x_test, y_test)
    report = classification_report(y_test, model.predict(x_test), zero_division=0)

    output.parent.mkdir(parents=True, exist_ok=True)
    dump(
        {
            "model": model,
            "feature_names": FEATURE_COLUMNS,
            "label_counts": dict(Counter(labels)),
            "test_accuracy": accuracy,
            "classification_report": report,
        },
        output,
    )

    return {
        "rows": len(rows),
        "classes": len(set(labels)),
        "accuracy": accuracy,
        "report": report,
        "label_counts": Counter(labels),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Train the MaestroInsights broad genre classifier.")
    parser.add_argument("--features", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    stats = train_model(args.features, args.output)
    print(f"Wrote {args.output}")
    print(f"Rows: {stats['rows']}")
    print(f"Classes: {stats['classes']}")
    print(f"Holdout accuracy: {stats['accuracy']:.3f}")
    print(stats["report"])
    for label, count in stats["label_counts"].most_common():
        print(f"{label}\t{count}")


if __name__ == "__main__":
    main()
