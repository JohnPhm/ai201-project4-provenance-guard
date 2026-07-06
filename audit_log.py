import json, os, threading

_LOG_PATH = os.path.join(os.path.dirname(__file__), "audit_log.jsonl")
_lock = threading.Lock()

def write_log_entry(entry: dict) -> None:
    with _lock, open(_LOG_PATH, "a") as f:
        f.write(json.dumps(entry) + "\n")

def get_log(limit: int = 20) -> list:
    if not os.path.exists(_LOG_PATH):
        return []
    with _lock, open(_LOG_PATH, "r") as f:
        lines = f.readlines()
    entries = [json.loads(l) for l in lines[-limit:]]
    entries.reverse()
    return entries