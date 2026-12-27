# SentinelAI

Explainable anomaly detection for HDFS logs: block-level features, Isolation Forest and
Random Forest, SHAP explanations, a risk score, a FastAPI backend and a Streamlit dashboard.

## Results (20% of blocks held out, 575,061 blocks in total)

| Model | Precision | Recall | F1 | PR-AUC |
| --- | --- | --- | --- | --- |
| Isolation Forest | 0.632 | 0.617 | 0.625 | 0.68 |
| Random Forest | 0.998 | 0.999 | 0.999 | 1.00 |

Many blocks have identical event counts, so the Random Forest scores are optimistic and
should not be expected on another system.

## Data

Download HDFS_v1 from LogHub (https://github.com/logpai/loghub) into `data/raw/`.
Cite LogHub if you use it.

## Run

Build the results once on your machine:

    pip install pandas scikit-learn joblib shap
    python build_feature.py
    python train.py
    python explain.py

Then start the app:

    docker compose up --build

Dashboard: http://127.0.0.1:8501. API docs: http://127.0.0.1:8000/docs.

## Features

Login with hashed passwords and roles, investigation notes and audit log, log upload,
rule-based login monitoring (with generated demo data) and a template incident summary.

Create a user with `python users.py`. Run tests with `pytest`.

## Limitations

For local use only: there is no HTTPS. The incident summary is a template, not an AI model.
Uploaded partial logs give unreliable scores, because the models learned from complete
block histories. The Model performance table is typed in from one training run.
