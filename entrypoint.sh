#!/bin/bash

# Set default port if not provided
PORT=${PORT:-8999}

gunicorn -w 4 -b 0.0.0.0:$PORT production:app