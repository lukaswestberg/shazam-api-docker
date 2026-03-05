from logging.config import dictConfig
import logging


LOG_CONFIG = {
    "version": 1,
    "disable_existing_loggers": True,
    "formatters": {
        "default": {
            "format": "[%(asctime)s] [%(name)s] %(levelname)s in %(module)s: %(message)s",
        }
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stdout",
            "formatter": "default",
            "level": logging.INFO,
        },
        "file": {
            "class": "logging.FileHandler",
            "filename": "app.log",
            "formatter": "default",
            "level": logging.DEBUG,
        }
    },
    "loggers": {
        "": { # root logger
            "handlers": ["console", "file"],
            "level": logging.DEBUG,
        },
        "symphonia_bundle_mp3.demuxer": { # suppress noisy logger from symphonia
            "handlers": ["console", "file"],
            "level": logging.ERROR,
        }
    }
}

def setup_logging():
    dictConfig(LOG_CONFIG)