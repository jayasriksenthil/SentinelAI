"""Log parsing shared by training and upload."""
import re

BLOCK = re.compile(r"blk_-?\d+")


def event_type(component, message):
    """Remove the changing parts, so similar messages look the same."""
    text = BLOCK.sub("BLK", message)
    text = re.sub(r"/?\d+\.\d+\.\d+\.\d+(:\d+)?", "IP", text)
    text = re.sub(r"/\S+", "PATH", text)
    text = re.sub(r"\d+", "NUM", text)
    text = re.sub(r"\b(BLK|IP)(,? +\1)+", r"\1", text)
    return component + " " + text.strip()
