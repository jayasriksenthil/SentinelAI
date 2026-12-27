"""Score an uploaded HDFS log with the trained models."""
from collections import Counter, defaultdict

import joblib
import pandas as pd
import shap

from build_common import BLOCK, event_type


def analyze(text):
    codes = pd.read_csv("data/event_types.csv").set_index("meaning")["code"].to_dict()
    meanings = {code: meaning for meaning, code in codes.items()}
    iso = joblib.load("models/isolation_forest.joblib")
    forest = joblib.load("models/random_forest.joblib")

    blocks = defaultdict(Counter)
    for line in text.splitlines():
        parts = line.split(" ", 5)
        if len(parts) != 6:
            continue
        level, component, message = parts[3], parts[4].rstrip(":"), parts[5]
        code = codes.get(event_type(component, message), "rare_events")
        for block in set(BLOCK.findall(message)):
            blocks[block].update({"total_lines": 1, "warn_count": int(level == "WARN"), code: 1})
    if not blocks:
        return []

    X = pd.DataFrame.from_dict(blocks, orient="index")
    X = X.reindex(columns=forest.feature_names_in_, fill_value=0).fillna(0)
    A = (-iso.score_samples(X)).clip(0, 1)
    S = forest.predict_proba(X)[:, 1]
    F = 0.5 * (X["warn_count"] > 0) + 0.5 * (X["rare_events"] > 0)

    result = pd.DataFrame({"block_id": X.index, "anomaly_score": A.round(3),
                           "model_score": S.round(3), "rule_score": F.values})
    result["risk"] = (100 * (0.3 * A + 0.5 * S + 0.2 * F.values)).round(1)
    result = result.sort_values("risk", ascending=False).head(100)

    top = X.loc[result["block_id"]]
    values = shap.TreeExplainer(forest).shap_values(top)
    values = values[1] if isinstance(values, list) else values[:, :, 1]
    reasons = []
    for row, contribution in zip(top.to_dict("records"), values):
        pairs = sorted(zip(top.columns, contribution), key=lambda p: p[1], reverse=True)[:3]
        reasons.append(" | ".join(f"{meanings.get(n, n)} = {int(row[n])} (+{v:.2f})"
                                  for n, v in pairs if v > 0))
    result["reasons"] = reasons
    return result.to_dict("records")
