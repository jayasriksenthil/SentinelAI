# from pathlib import Path
# import joblib
# import pandas as pd
# from sklearn.ensemble import IsolationForest,RandomForestClassifier
# from sklearn.metrics import (average_precision_score,confusion_matrix,f1_score,precision_score,recall_score)
# from sklearn.model_selection import train_test_split

# data=pd.read_csv("data/features.csv")
# X=data.drop(columns=["block_id","label"])
# y=(data["label"]=="Anaomaly").astype(int)

# X_train,X_test,y_train,y_test=train_test_split(X,y,test_size=0.2,stratify=y,random_state=42)

# def report(name,predicted,score):
#     print(f"\n{name}")
#     print("Precision:", round(precision_score(y_test, predicted, zero_division=0), 3))
#     print("Recall:   ", round(recall_score(y_test, predicted), 3))
#     print("F1:       ", round(f1_score(y_test, predicted), 3))
#     print("PR-AUC:   ", round(average_precision_score(y_test, score), 3))
#     print(confusion_matrix(y_test, predicted))

# iso=IsolationForest(n_estimators=100,contamination=0.03,random_state=42,n_jobs=-1)
# iso.fit(X_train)
# report("Isolation Forest",(iso.predict(X_test)==-1).astype(int),-iso.score_samples(X_test))

# forest=RandomForestClassifier(n_estimators=100, class_weight="balanced",
#                                 random_state=42, n_jobs=-1)

# forest.fit(X_train, y_train)

# report("Random Forest", forest.predict(X_test), forest.predict_proba(X_test)[:, 1])
# Path("models").mkdir(exist_ok=True)
# joblib.dump(iso, "models/isolation_forest.joblib")
# joblib.dump(forest, "models/random_forest.joblib")
# print("\nModels saved in the models folder")

from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.metrics import (average_precision_score, confusion_matrix,
                             f1_score, precision_score, recall_score)
from sklearn.model_selection import train_test_split

data = pd.read_csv("data/features.csv")
X = data.drop(columns=["block_id", "label"])   # the inputs
y = (data["label"] == "Anomaly").astype(int)   # the answers: 1 = anomaly

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42)


def report(name, predicted, score):
    print(f"\n{name}")
    print("Precision:", round(precision_score(y_test, predicted, zero_division=0), 3))
    print("Recall:   ", round(recall_score(y_test, predicted), 3))
    print("F1:       ", round(f1_score(y_test, predicted), 3))
    print("PR-AUC:   ", round(average_precision_score(y_test, score), 3))
    print(confusion_matrix(y_test, predicted))


iso = IsolationForest(n_estimators=100, contamination=0.03, random_state=42, n_jobs=-1)
iso.fit(X_train)
report("Isolation Forest", (iso.predict(X_test) == -1).astype(int),
       -iso.score_samples(X_test))

forest = RandomForestClassifier(n_estimators=100, class_weight="balanced",
                                random_state=42, n_jobs=-1)
forest.fit(X_train, y_train)
report("Random Forest", forest.predict(X_test), forest.predict_proba(X_test)[:, 1])

Path("models").mkdir(exist_ok=True)
joblib.dump(iso, "models/isolation_forest.joblib")
joblib.dump(forest, "models/random_forest.joblib")
print("\nModels saved in the models folder")
