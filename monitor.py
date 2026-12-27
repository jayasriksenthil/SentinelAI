"""Rules that flag suspicious logins, plus clearly labelled demo data."""
import random
from datetime import datetime, timedelta

import pandas as pd


def find_suspicious(events):
    """events has columns: time (UTC), username, success (1 or 0)."""
    events = events.assign(time=pd.to_datetime(events["time"])).sort_values("time")
    findings = []
    for name, group in events.groupby("username"):
        failures = []
        burst_reported = False
        for row in group.itertuples():
            failures = [t for t in failures if row.time - t <= timedelta(minutes=10)]
            local = row.time + timedelta(hours=5, minutes=30)  # India time
            if not row.success:
                if not failures:
                    burst_reported = False
                failures.append(row.time)
                if len(failures) >= 5 and not burst_reported:
                    findings.append((local, name, "High", "5 or more failures in 10 minutes"))
                    burst_reported = True
                continue
            if len(failures) >= 3:
                findings.append((local, name, "High", "Success after repeated failures"))
            if local.hour < 5:
                findings.append((local, name, "Medium", "Login between midnight and 5 am"))
            failures = []
    result = pd.DataFrame(findings, columns=["time (IST)", "username", "severity", "reason"])
    return result.sort_values("time (IST)", ascending=False)


def demo_events():
    """GENERATED data for demonstration. These are not real logins."""
    random.seed(7)
    start = datetime(2026, 12, 1)
    rows = []
    for day in range(14):
        for name in ["demo_asha", "demo_ravi", "demo_meena"]:
            time = start + timedelta(days=day, hours=random.randint(4, 11),
                                     minutes=random.randint(0, 59))
            rows.append((time, name, int(random.random() > 0.05)))
    attack = start + timedelta(days=10, hours=20)  # 1:30 am India time
    rows += [(attack + timedelta(seconds=20 * i), "demo_ravi", 0) for i in range(8)]
    rows.append((attack + timedelta(minutes=4), "demo_ravi", 1))
    return pd.DataFrame(rows, columns=["time", "username", "success"])
