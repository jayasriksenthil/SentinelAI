import joblib
import pandas as pd
import shap
from sklearn.model_selection import train_test_split

data = pd.read_csv("data/features.csv")
y = (data["label"] == "Anomaly").astype(int)
_, test = train_test_split(data, test_size=0.2, stratify=y, random_state=42)  # same split as train.py
X = test.drop(columns=["block_id", "label"])

iso = joblib.load("models/isolation_forest.joblib")
forest = joblib.load("models/random_forest.joblib")
events = pd.read_csv("data/event_types.csv").set_index("code")["meaning"].to_dict()

# Three parts of the risk score, each from 0 to 1
raw = -iso.score_samples(X)
A = (raw - raw.min()) / (raw.max() - raw.min())
S = forest.predict_proba(X)[:, 1]
F = 0.5 * (X["warn_count"] > 0) + 0.5 * (X["rare_events"] > 0)

alerts = test[["block_id"]].assign(anomaly_score=A, model_score=S, rule_score=F)
alerts["risk"] = (100 * (0.3 * A + 0.5 * S + 0.2 * F)).round(1)
alerts = alerts.sort_values("risk", ascending=False).head(200)

# SHAP: which features pushed each of these blocks towards "anomaly"
top = X.loc[alerts.index]
values = shap.TreeExplainer(forest).shap_values(top)
values = values[1] if isinstance(values, list) else values[:, :, 1]

reasons = []
for row, contribution in zip(top.to_dict("records"), values):
    pairs = sorted(zip(top.columns, contribution), key=lambda p: p[1], reverse=True)[:3]
    reasons.append(" | ".join(
        f"{events.get(name, name)} = {row[name]} (+{push:.2f})"
        for name, push in pairs if push > 0))
alerts["reasons"] = reasons

alerts.round(3).to_csv("data/alerts.csv", index=False)
print(alerts[["block_id", "risk"]].head(10).to_string(index=False))
print("\nTop alert reasons:\n", alerts["reasons"].iloc[0].replace(" | ", "\n "))
print("\nSaved", len(alerts), "alerts to data/alerts.csv")
