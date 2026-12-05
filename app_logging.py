import logging

# Configure a simple central logger for the project
logger = logging.getLogger("app")
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter(
        "[%(asctime)s] %(levelname)s in %(module)s: %(message)s"
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

# Expose a simple helper to log errors consistently

def log_error(message: str, exc: Exception = None) -> None:
    if exc:
        logger.error(f"{message} – {exc}")
    else:
        logger.error(message)
