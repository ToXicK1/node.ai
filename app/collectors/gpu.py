from __future__ import annotations

import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class GpuMetrics:
    utilization_percent: float | None = None
    memory_used_mb: float | None = None
    memory_total_mb: float | None = None
    temperature_celsius: float | None = None


class NvidiaGpuCollector:
    def __init__(self) -> None:
        self._nvml = None
        self._available = False
        self._initialize()

    def _initialize(self) -> None:
        try:
            import pynvml

            pynvml.nvmlInit()
            if pynvml.nvmlDeviceGetCount() > 0:
                self._nvml = pynvml
                self._available = True
        except Exception as exc:
            logger.debug("NVML unavailable; GPU metrics disabled", extra={"error": str(exc)})

    def collect(self) -> GpuMetrics:
        if not self._available or self._nvml is None:
            return GpuMetrics()

        try:
            handle = self._nvml.nvmlDeviceGetHandleByIndex(0)
            utilization = self._nvml.nvmlDeviceGetUtilizationRates(handle)
            memory = self._nvml.nvmlDeviceGetMemoryInfo(handle)
            temperature = self._nvml.nvmlDeviceGetTemperature(
                handle,
                self._nvml.NVML_TEMPERATURE_GPU,
            )

            return GpuMetrics(
                utilization_percent=float(utilization.gpu),
                memory_used_mb=round(memory.used / 1024 / 1024, 2),
                memory_total_mb=round(memory.total / 1024 / 1024, 2),
                temperature_celsius=float(temperature),
            )
        except Exception as exc:
            logger.warning("Failed to collect GPU metrics", extra={"error": str(exc)})
            return GpuMetrics()
