#Read the full HDFS log one line at a time and summarise every block.
import re
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

FOLDER = Path("data/raw")
LOG = next(FOLDER.rglob("HDFS.log"))
LABELS = next(FOLDER.rglob("anomaly_label.csv"))

BLOCK = re.compile(r"blk_-?\d+")


def event_type(component, message):
    #Remove the changing parts, so similar messages look the same.
    text = BLOCK.sub("BLK", message)
    text = re.sub(r"/?\d+\.\d+\.\d+\.\d+(:\d+)?", "IP", text)
    text = re.sub(r"/\S+", "PATH", text)
    text = re.sub(r"\d+", "NUM", text)
    text = re.sub(r"\b(BLK|IP)(,? +\1)+", r"\1", text)
    return component + " " + text.strip()


counts = defaultdict(Counter)  # our "note": one set of counts per block
totals = Counter()             # how often each event type appears

with open(LOG, errors="replace") as file:
    for number, line in enumerate(file, start=1):
        parts = line.split(" ", 5)
        if len(parts) != 6:
            continue
        level, component, message = parts[3], parts[4].rstrip(":"), parts[5]
        event = event_type(component, message)
        totals[event] += 1
        for block in set(BLOCK.findall(message)):
            counts[block]["total_lines"] += 1
            counts[block]["warn_count"] += level == "WARN"
            counts[block][event] += 1
        if number % 1_000_000 == 0:
            print(f"{number:,} lines done")

# Keep common event types; add the rare ones together
common = [event for event, n in totals.most_common() if n >= 100]
names = {event: f"E{i}" for i, event in enumerate(common, start=1)}

rows = []
for block, note in counts.items():
    row = {"block_id": block, "total_lines": note["total_lines"],
           "warn_count": note["warn_count"], "rare_events": 0}
    row.update(dict.fromkeys(names.values(), 0))
    for key, n in note.items():
        if key in names:
            row[names[key]] = n
        elif key not in ("total_lines", "warn_count"):
            row["rare_events"] += n
    rows.append(row)

features = pd.DataFrame(rows)
labels = pd.read_csv(LABELS).rename(columns={"BlockId": "block_id", "Label": "label"})
features = features.merge(labels, on="block_id")

features.to_csv("data/features.csv", index=False)
pd.DataFrame({"code": names.values(), "meaning": names.keys()}).to_csv(
    "data/event_types.csv", index=False)

print("Blocks:", len(features))
print("Event types:", len(names))
print(features["label"].value_counts())
