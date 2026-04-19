import os
import time
import logging
from apscheduler.schedulers.background import BackgroundScheduler
from core.config import settings

logger = logging.getLogger(__name__)


def cleanup_old_files():
    """Remove download files older than MAX_FILE_AGE_SECONDS."""
    now = time.time()
    removed = 0
    try:
        for fname in os.listdir(settings.DOWNLOAD_DIR):
            fpath = os.path.join(settings.DOWNLOAD_DIR, fname)
            if os.path.isfile(fpath):
                age = now - os.path.getmtime(fpath)
                if age > settings.MAX_FILE_AGE_SECONDS:
                    os.remove(fpath)
                    removed += 1
    except FileNotFoundError:
        pass
    if removed:
        logger.info(f"Cleanup: removed {removed} stale file(s).")


def start_cleanup_scheduler() -> BackgroundScheduler:
    scheduler = BackgroundScheduler()
    scheduler.add_job(
        cleanup_old_files,
        "interval",
        seconds=settings.CLEANUP_INTERVAL_SECONDS,
        id="cleanup",
    )
    scheduler.start()
    return scheduler
