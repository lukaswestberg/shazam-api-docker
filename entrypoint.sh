#!/bin/bash

# Set default port if not provided
PORT=${PORT:-8999}
WORKERS=${WORKERS:-4}

gunicorn -w $WORKERS -b 0.0.0.0:$PORT production:app