"""Train on your own labels, evaluate honestly.

- Each label is matched with the features of the 5 minutes before it.
- "drifting" and "distracted" count as distracted (1), "focused" as 0; "break" is skipped.
- Split by TIME: train on the earliest 70% of labels, test on the latest 30%.
  A random split would leak (two labels 20 minutes apart look almost the same).
- The model must beat the hand-written rule baseline on the same test set.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import features as F
from .labels import load as load_labels
from .samples import load as load_samples

MIN_LABELS = 20


def build_dataset(samples, labels):
    X, y, ts = [], [], []
    for t, label in sorted(labels):
        if label == "break":
            continue
        f = F.compute(F.window(samples, t))
        if f is None:
            continue
        X.append(F.vector(f))
        y.append(1 if label in ("drifting", "distracted") else 0)
        ts.append(t)
    return X, y, ts


def prf(y_true, y_pred):
    tp = sum(t and p for t, p in zip(y_true, y_pred))
    fp = sum((not t) and p for t, p in zip(y_true, y_pred))
    fn = sum(t and (not p) for t, p in zip(y_true, y_pred))
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return {"precision": p, "recall": r, "f1": 2 * p * r / (p + r) if p + r else 0.0}


def best_threshold(y, scores):
    cands = sorted(set(scores)) or [0.5]
    return max(cands, key=lambda t: prf(y, [s >= t for s in scores])["f1"])


def train(data_dir: Path, log=print) -> dict | None:
    samples = load_samples(data_dir / "samples.csv")
    labels = load_labels(data_dir / "labels.csv")
    X, y, _ = build_dataset(samples, labels)
    if len(y) < MIN_LABELS or len(set(y)) < 2:
        log(f"Need at least {MIN_LABELS} labelled moments with both focused and distracted answers; have {len(y)}.")
        log("Keep Attention-Guard running and answer the check-ins. Until then it uses the rule-based score.")
        return None

    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    import joblib

    cut = int(len(y) * 0.7)
    Xtr, ytr, Xte, yte = X[:cut], y[:cut], X[cut:], y[cut:]
    model = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=1000))
    model.fit(Xtr, ytr)
    p_tr = model.predict_proba(Xtr)[:, 1].tolist()
    p_te = model.predict_proba(Xte)[:, 1].tolist()
    t_model = best_threshold(ytr, p_tr)

    names = F.FEATURE_NAMES
    rule_tr = [F.rule_score(dict(zip(names, x))) for x in Xtr]
    rule_te = [F.rule_score(dict(zip(names, x))) for x in Xte]
    t_rule = best_threshold(ytr, rule_tr)

    metrics = {
        "labels_used": len(y),
        "train": cut,
        "test": len(y) - cut,
        "test_distracted_share": sum(yte) / max(len(yte), 1),
        "model": prf(yte, [p >= t_model for p in p_te]) | {"threshold": t_model},
        "rule_baseline": prf(yte, [s >= t_rule for s in rule_te]) | {"threshold": t_rule},
        "weights": dict(zip(names, model[-1].coef_[0].round(3).tolist())),
    }
    joblib.dump({"model": model, "threshold": t_model, "features": names}, data_dir / "model.joblib")
    (data_dir / "metrics.json").write_text(json.dumps(metrics, indent=2))
    m, b = metrics["model"], metrics["rule_baseline"]
    log(f"trained on {cut} labels, tested on the {len(y) - cut} most recent")
    log(f"model    precision {m['precision']:.2f}  recall {m['recall']:.2f}  F1 {m['f1']:.2f}")
    log(f"baseline precision {b['precision']:.2f}  recall {b['recall']:.2f}  F1 {b['f1']:.2f}")
    log("strongest signals: " + ", ".join(f"{k} {v:+.2f}" for k, v in sorted(metrics["weights"].items(), key=lambda kv: -abs(kv[1]))[:3]))
    return metrics
