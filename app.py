from flask import Flask, request, jsonify
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import uuid
from datetime import datetime, timezone

from detection import compute_llm_signal
from stylometric import compute_stylometric_signal
from scoring import combine_confidence, label_from_confidence
from audit_log import write_log_entry, get_log
from submission_store import save_submission, get_submission, update_status

app = Flask(__name__)
limiter = Limiter(get_remote_address, app=app, default_limits=[], storage_uri="memory://",)

@app.route("/submit", methods=["POST"])
@limiter.limit("10 per minute;100 per day")
def submit():
    data = request.get_json(silent=True)
    if not data or "text" not in data or "creator_id" not in data:
        return jsonify({"error": "text and creator_id are required"}), 400

    text, creator_id = data["text"], data["creator_id"]
    if not isinstance(text, str) or not text.strip():
        return jsonify({"error": "text must be a non-empty string"}), 400

    content_id = str(uuid.uuid4())

    try:
        signal1 = compute_llm_signal(text)
    except Exception as e:
        return jsonify({"error": f"detection signal 1 failed: {e}"}), 502

    signal2 = compute_stylometric_signal(text)
    confidence = combine_confidence(signal1["score"], signal2["score"])
    label = label_from_confidence(confidence)

    save_submission(content_id, {
        "creator_id": creator_id,
        "attribution": label,
        "confidence": confidence,
        "status": "classified",
    })

    write_log_entry({
        "event": "classification",
        "content_id": content_id,
        "creator_id": creator_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "attribution": label,
        "confidence": round(confidence, 4),
        "signal1_llm_score": round(signal1["score"], 4),
        "signal1_reasoning": signal1["reasoning"],
        "signal2_stylometric_score": round(signal2["score"], 4),
        "signal2_metrics": signal2["metrics"],
        "status": "classified",
    })

    return jsonify({
        "content_id": content_id,
        "attribution": label,
        "confidence": round(confidence, 4),
        "label": label,
    })

@app.route("/appeal", methods=["POST"])
def appeal():
    data = request.get_json(silent=True)
    if not data or "content_id" not in data or "creator_reasoning" not in data:
        return jsonify({"error": "content_id and creator_reasoning are required"}), 400

    content_id = data["content_id"]
    creator_reasoning = data["creator_reasoning"]

    submission = get_submission(content_id)
    if submission is None:
        return jsonify({"error": "content_id not found"}), 404

    updated = update_status(content_id, "under_review")
    if not updated:
        return jsonify({"error": "failed to update status"}), 500

    write_log_entry({
        "event": "appeal",
        "content_id": content_id,
        "creator_id": submission["creator_id"],
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "original_attribution": submission["attribution"],
        "original_confidence": submission["confidence"],
        "appeal_reasoning": creator_reasoning,
        "status": "under_review",
    })

    return jsonify({
        "content_id": content_id,
        "status": "under_review",
        "message": "Appeal received and logged for review.",
    })

@app.route("/log", methods=["GET"])
def log():
    return jsonify({"entries": get_log(request.args.get("limit", 20, type=int))})

if __name__ == "__main__":
    app.run(debug=True)