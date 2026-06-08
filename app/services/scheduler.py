import logging
import threading

from app.database.session import SessionLocal
from app.services.metrics_service import MetricsService

logger = logging.getLogger(__name__)


class MetricsScheduler:
    def __init__(self, metrics_service: MetricsService, interval_seconds: int) -> None:
        self.metrics_service = metrics_service
        self.interval_seconds = interval_seconds
        self._stop_event = threading.Event()
        self._thread = threading.Thread(target=self._run, name="metrics-collector", daemon=True)

    def start(self) -> None:
        if not self._thread.is_alive():
            logger.info("Starting metrics collector", extra={"interval_seconds": self.interval_seconds})
            self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread.is_alive():
            self._thread.join(timeout=self.interval_seconds + 1)

    def _run(self) -> None:
        while not self._stop_event.is_set():
            db = SessionLocal()
            try:
                self.metrics_service.collect_and_store(db)
                logger.info("Collected metrics")
            except Exception:
                logger.exception("Metrics collection failed")
            finally:
                db.close()
            self._stop_event.wait(self.interval_seconds)
