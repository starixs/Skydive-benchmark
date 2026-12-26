import datetime as dt
import json
from pathlib import Path

def beijing():
    source = Path(__file__).with_name("clock.json")
    return dt.datetime.fromisoformat(json.loads(source.read_text(encoding="utf-8"))["frozen"])

def utc():
    return beijing().astimezone(dt.timezone.utc)
