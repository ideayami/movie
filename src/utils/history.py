import json
from pathlib import Path

PATH = Path("data/history.json")


def load_history():
    PATH.parent.mkdir(parents=True, exist_ok=True)
    if not PATH.exists():
        return {"posted": [], "pending": []}
    try:
        return json.loads(PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        raise RuntimeError("history.json is invalid; refusing to risk duplicate uploads.")


def save_history(data):
    PATH.parent.mkdir(parents=True, exist_ok=True)
    temp = PATH.with_suffix(".json.tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(PATH)
