from __future__ import annotations

import psutil

from app.collectors.gpu import GpuMetrics, NvidiaGpuCollector


class SystemMetricsCollector:
    def __init__(self, gpu_collector: NvidiaGpuCollector | None = None) -> None:
        self.gpu_collector = gpu_collector or NvidiaGpuCollector()

    def collect(self) -> dict:
        network = psutil.net_io_counters()
        disk = psutil.disk_usage("/")
        memory = psutil.virtual_memory()
        gpu: GpuMetrics = self.gpu_collector.collect()

        return {
            "cpu_percent": psutil.cpu_percent(interval=None),
            "memory_percent": memory.percent,
            "disk_percent": disk.percent,
            "network_bytes_sent": network.bytes_sent,
            "network_bytes_recv": network.bytes_recv,
            "gpu_percent": gpu.utilization_percent,
            "gpu_memory_used_mb": gpu.memory_used_mb,
            "gpu_memory_total_mb": gpu.memory_total_mb,
            "gpu_temperature_celsius": gpu.temperature_celsius,
        }
