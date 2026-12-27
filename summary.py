"""Template-based incident summary. It restates evidence; it is not an AI model."""


def summarize(alert):
    risk = float(alert["risk"])
    level = "High" if risk >= 80 else "Medium" if risk >= 50 else "Low"
    reasons = [r for r in str(alert["reasons"]).split(" | ") if r and r != "nan"]
    lines = [f"{level} priority: block {alert['block_id']} has a risk score of {risk}/100.",
             "Evidence that pushed the model towards anomaly:"]
    lines += [f"- {r}" for r in reasons] or ["- No single feature stood out."]
    lines += ["Suggested checks:",
              "- Read all log lines for this block ID in time order.",
              "- Check the DataNodes named in those lines for disk or network errors.",
              "- Confirm whether the block still has the expected number of copies.",
              "This is a model flag, not proof of an attack or a fault."]
    return "\n".join(lines)
