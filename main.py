import logging

logging.basicConfig(level=logging.INFO)

import os
import tempfile
from pathlib import Path

from flask import Flask, jsonify, request
from flask_cors import CORS
import requests

from lib.shazam import extract_audio_from_video, recognize_music


app = Flask(__name__)
CORS(app)

def _download_temp_file(url: str) -> Path:
    response = requests.get(url)
    response.raise_for_status()

    temp_file = tempfile.NamedTemporaryFile(delete=False)
    with open(temp_file.name, "wb") as f:
        f.write(response.content)

    return Path(temp_file.name)

def _extract_audio_bytes(video_url: str) -> bytes:
    temp_video_path = _download_temp_file(video_url)
    try:
        audio_bytes = extract_audio_from_video(str(temp_video_path))
    finally:
        os.remove(temp_video_path)
    return audio_bytes

@app.route("/recognize", methods=["POST"])
def recognize():
    options = []
    # Add the form video_url parameter
    options.append(request.form.get("video_url"))
    # Add the JSON video_url parameter
    json_data = request.get_json(silent=True) or {}
    options.append(json_data.get("video_url"))
    # Add the query parameter video_url
    options.append(request.args.get("video_url"))
    
    video_url = next((opt for opt in options if opt), None)
    
    logging.info(f"Received video_url: {video_url}")

    # Validate input
    if not video_url:
        return jsonify({"error": "video_url is required"}), 400

    try:
        audio_bytes = _extract_audio_bytes(video_url)
        if not audio_bytes:
            logging.error("Failed to extract audio from video")
            return jsonify({"error": "could not read file"}), 400

        result = recognize_music(audio_bytes)
        logging.info(f"Recognition successful for video_url: {video_url}")
        logging.debug(f"Recognition result: {result}")
        return jsonify({"result": result}), 200
    except Exception as exc:  # surface unexpected issues
        logging.exception("Error during recognition")
        return jsonify({"error": str(exc)}), 500

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("FLASK_PORT", "8999")),
        debug=os.getenv("FLASK_DEBUG", "0") == "1",
    )
