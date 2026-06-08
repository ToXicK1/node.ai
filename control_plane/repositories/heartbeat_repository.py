from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from control_plane.models.heartbeat import Heartbeat


class HeartbeatRepository:
    def create(
        self,
        db: Session,
        *,
        agent_id: int,
        node_id: int,
        status: str,
        metadata_json: dict | None,
    ) -> Heartbeat:
        heartbeat = Heartbeat(
            agent_id=agent_id,
            node_id=node_id,
            status=status,
            metadata_json=metadata_json,
        )
        db.add(heartbeat)
        db.flush()
        return heartbeat

    def latest_for_node(self, db: Session, node_id: int) -> Heartbeat | None:
        return db.execute(
            select(Heartbeat)
            .where(Heartbeat.node_id == node_id)
            .order_by(desc(Heartbeat.observed_at), desc(Heartbeat.id))
            .limit(1)
        ).scalar_one_or_none()
