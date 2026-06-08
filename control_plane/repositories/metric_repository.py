from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from control_plane.models.metric import Metric


class MetricRepository:
    def create(self, db: Session, **values) -> Metric:
        metric = Metric(**values)
        db.add(metric)
        db.flush()
        return metric

    def latest_for_node(self, db: Session, node_id: int) -> Metric | None:
        return db.execute(
            select(Metric)
            .where(Metric.node_id == node_id)
            .order_by(desc(Metric.observed_at), desc(Metric.id))
            .limit(1)
        ).scalar_one_or_none()

    def latest_per_node(self, db: Session, node_ids: list[int]) -> dict[int, Metric]:
        latest = {}
        for node_id in node_ids:
            metric = self.latest_for_node(db, node_id)
            if metric is not None:
                latest[node_id] = metric
        return latest
