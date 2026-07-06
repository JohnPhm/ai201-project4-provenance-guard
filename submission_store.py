import threading

_lock = threading.Lock()
_submissions = {}

def save_submission(content_id: str, record: dict) -> None:
    with _lock:
        _submissions[content_id] = record

def get_submission(content_id: str) -> dict | None:
    with _lock:
        return _submissions.get(content_id)

def update_status(content_id: str, status: str) -> bool:
    with _lock:
        if content_id not in _submissions:
            return False
        _submissions[content_id]["status"] = status
        return True