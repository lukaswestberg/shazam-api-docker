"""WSGI entrypoint for production servers (e.g., gunicorn/uwsgi).

Usage example with gunicorn:
	gunicorn -w 4 -b 0.0.0.0:8999 production:app
"""

from main import app  # exposes the Flask WSGI callable as `app`


if __name__ == "__main__":
	# Optional: allow running directly for quick local checks
	app.run(host="0.0.0.0", port=8999)
