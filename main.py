from lib.logging import setup_logging, logging
setup_logging()

import os
import tempfile
import json
from pathlib import Path

from flask import Flask, jsonify, request
from flask_cors import CORS
import requests

from lib.shazam import (
    extract_audio_from_video, 
    extract_audio_file_from_video,
    recognize_music
)

app = Flask(__name__)
CORS(app)

logger = logging.getLogger("main")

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

def _extract_audio_file(video_url: str) -> Path:
    temp_video_path = _download_temp_file(video_url)
    try:
        audio_file = extract_audio_file_from_video(str(temp_video_path), loop_count=3)
    finally:
        os.remove(temp_video_path)
        
    logger.info(f"Extracted audio file: {audio_file}")
    return audio_file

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

    logger.info(f"Received video_url: {video_url}")

    # Validate input
    if not video_url:
        return jsonify({"error": "video_url is required"}), 400

    try:
        # audio_bytes = _extract_audio_bytes(video_url)
        # if not audio_bytes:
        #     logger.error("Failed to extract audio from video")
        #     return jsonify({"error": "could not read file"}), 400
        # result = recognize_music(audio_bytes)
        
        audio_file = _extract_audio_file(video_url)
        if not audio_file or not audio_file.exists():
            logger.error("Failed to extract audio file from video")
            return jsonify({"error": "could not read file"}), 400
        
        # Do the recognition using the audio file
        result = recognize_music(audio_file)
        
        # Clean up the temporary audio file
        # if audio_file.exists():
        #     os.remove(audio_file)

        logger.info(f"Recognition request for video_url: {video_url}")
        logger.debug(f"Recognition result: {result}")

        # Check if there is any data
        if not result.matches or len(result.matches) == 0:
            logger.info("No matches found")
            return jsonify({"error": "no matches found"}), 404

        return jsonify({"result": result}), 200
    
    except Exception as exc:  # surface unexpected issues
        logger.exception("Error during recognition")
        return jsonify({"error": str(exc)}), 500

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("FLASK_PORT", "8999")),
        debug=os.getenv("DEBUG", "0") == "1",
    )
