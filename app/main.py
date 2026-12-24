import os
from pathlib import Path

from flask import Flask, jsonify

from validator import check_directory

app = Flask(__name__)

DESIRED_DIR = Path(os.getenv("DESIRED_DIR", "configs/desired"))
LIVE_DIR = Path(os.getenv("LIVE_DIR", "configs/live"))


@app.get("/healthz")
def healthz():
    return jsonify({"status": "ok"}), 200


@app.get("/readyz")
def readyz():
    if DESIRED_DIR.exists() and LIVE_DIR.exists():
        return jsonify({"status": "ready"}), 200
    return jsonify({"status": "not_ready", "reason": "config dirs missing"}), 503


@app.get("/drift")
def drift():
    report = check_directory(DESIRED_DIR, LIVE_DIR)
    status = 200 if report["summary"]["drifted_devices"] == 0 else 200
    return jsonify(report), status


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "8080")))
