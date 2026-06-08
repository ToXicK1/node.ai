from datetime import datetime

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.collectors.system import SystemMetricsCollector
from app.models.metric import Metric
from app.services.node_service import NodeService


class MetricsService:
    def __init__(
        self,
        collector: SystemMetricsCollector | None = None,
        node_service: NodeService | None = None,
    ) -> None:
        self.collector = collector or SystemMetricsCollector()
        self.node_service = node_service or NodeService()

    def collect_and_store(self, db: Session) -> Metric:
        node = self.node_service.get_or_create_current_node(db)
        metric = Metric(node_id=node.id, **self.collector.collect())
        db.add(metric)
        db.commit()
        db.refresh(metric)
        return metric

    def get_latest_metric(self, db: Session) -> Metric | None:
        return db.execute(
            select(Metric).order_by(desc(Metric.timestamp), desc(Metric.id)).limit(1)
        ).scalar_one_or_none()

    def get_metric_history(
        self,
        db: Session,
        limit: int = 100,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
    ) -> list[Metric]:
        query = select(Metric).order_by(desc(Metric.timestamp), desc(Metric.id)).limit(limit)
        if start_time is not None:
            query = query.where(Metric.timestamp >= start_time)
        if end_time is not None:
            query = query.where(Metric.timestamp <= end_time)
        return list(db.execute(query).scalars().all())
