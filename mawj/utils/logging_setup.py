"""
Central logging for Mawj (مَوْج).

Logs go to a size-capped rotating file in the per-user logs folder, so crashes
in the packaged app (which has no console) are always diagnosable. Paths and
errors are logged; audio content, transcripts and personal data never are.
"""

import logging
import logging.handlers
import os
import sys
import threading

from mawj.utils.paths import logs_dir

LOG_FILE_NAME = "mawj.log"
_configured = False


def get_log_file_path() -> str:
    return os.path.join(logs_dir(), LOG_FILE_NAME)


def setup_logging(level: int = logging.INFO) -> str:
    """Configure root logging once. Returns the log file path."""
    global _configured
    log_path = get_log_file_path()
    if _configured:
        return log_path

    root = logging.getLogger()
    root.setLevel(level)
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")

    try:
        file_handler = logging.handlers.RotatingFileHandler(
            log_path, maxBytes=2 * 1024 * 1024, backupCount=3, encoding="utf-8"
        )
        file_handler.setFormatter(fmt)
        root.addHandler(file_handler)
    except OSError:
        pass  # Read-only profile: fall back to stderr only

    if sys.stderr is not None:
        stream = logging.StreamHandler()
        stream.setFormatter(fmt)
        root.addHandler(stream)

    def _excepthook(exc_type, exc, tb):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc, tb)
            return
        logging.getLogger("mawj").critical("Uncaught exception", exc_info=(exc_type, exc, tb))

    def _thread_excepthook(args):
        logging.getLogger("mawj").critical(
            "Uncaught exception in thread %s", args.thread.name if args.thread else "?",
            exc_info=(args.exc_type, args.exc_value, args.exc_traceback),
        )

    sys.excepthook = _excepthook
    threading.excepthook = _thread_excepthook
    _configured = True
    return log_path
