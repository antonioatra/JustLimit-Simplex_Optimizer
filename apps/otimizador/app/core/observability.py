import logging
from typing import Optional


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )


def get_job_logger(job_id: Optional[str] = None) -> logging.LoggerAdapter:
    logger = logging.getLogger("backend.jobs")
    return logging.LoggerAdapter(logger, {"job_id": job_id or "-"})
