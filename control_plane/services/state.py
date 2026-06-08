from datetime import datetime, timezone

from control_plane.core.config import get_settings
from control_plane.models.heartbeat import Heartbeat
from control_plane.models.metric import Metric

ONLINE = "ONLINE"
OFFLINE = "OFFLINE"
DEGRADED = "DEGRADED"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _as_aware(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def compute_node_state(
    latest_heartbeat: Heartbeat | None,
    latest_metric: Metric | None,
    *,
    now: datetime | None = None,
) -> str:
    settings = get_settings()
    current_time = now or utc_now()
    if latest_heartbeat is None:
        return OFFLINE

    heartbeat_age = (_as_aware(current_time) - _as_aware(latest_heartbeat.observed_at)).total_seconds()
    if heartbeat_age > settings.offline_after_seconds:
        return OFFLINE

    if latest_heartbeat.status.upper() not in {"OK", "HEALTHY", "ONLINE"}:
        return DEGRADED

    if latest_metric is None:
        return ONLINE

    if (
        latest_metric.cpu_percent >= settings.degraded_cpu_percent
        or latest_metric.memory_percent >= settings.degraded_memory_percent
        or latest_metric.disk_percent >= settings.degraded_disk_percent
        or (
            latest_metric.gpu_temperature_celsius is not None
            and latest_metric.gpu_temperature_celsius >= settings.degraded_gpu_temperature_celsius
        )
    ):
        return DEGRADED

    return ONLINE
