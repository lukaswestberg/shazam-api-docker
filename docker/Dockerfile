FROM python:3.12-slim

# Install ffmpeg for audio processing
RUN apt-get update && apt-get install -y ffmpeg && rm -rf /var/lib/apt/lists/*

# Work dir
WORKDIR /app

# Copy requirements first to leverage Docker cache
COPY requirements.txt .

# Install pip dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application code
COPY . /app

# Expose the port the app runs on (from env variable)
EXPOSE 8999

# Make sure the entrypoint script is executable
RUN chmod +x /app/entrypoint.sh

# Set the entrypoint to run the application
ENTRYPOINT ["/app/entrypoint.sh"]