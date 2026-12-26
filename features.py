
import sqlite3
import pandas as pd

conn = sqlite3.connect("data/sentinelai.db")
df = pd.read_sql("SELECT * FROM logs", conn)
conn.close()
print(df.head())
print("Total records:",len(df))
print("columns:",df.columns.tolist())

df["is_warn"] = (df["level"] == "WARN").astype(int)

print(df[["level", "is_warn"]].head(10))
print(df["is_warn"].value_counts())
feature=df.groupby("block_id").agg(
    totallines=("message","count"),
    warn_count=("is_warn","sum"),
    unique_comp=("component","nunique")

).reset_index()

print(feature.head(10))
print("Total blocks:", len(feature))

print(feature["totallines"].value_counts().sort_index())

print("Maximum log lines in a block:",
      feature["totallines"].max())

print("Blocks with multiple log entries:",
      (feature["totallines"] > 1).sum())

print("Blocks with warnings:",
      (feature["warn_count"] > 0).sum())

print("Maximum warnings in a block:",
      feature["warn_count"].max())

print("Warning distribution:")
print(feature["warn_count"].value_counts().sort_index())