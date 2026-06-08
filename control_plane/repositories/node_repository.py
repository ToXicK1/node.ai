from sqlalchemy import select
from sqlalchemy.orm import Session

from control_plane.models.node import Node


class NodeRepository:
    def get(self, db: Session, node_id: int) -> Node | None:
        return db.get(Node, node_id)

    def get_by_hostname(self, db: Session, hostname: str) -> Node | None:
        return db.execute(select(Node).where(Node.hostname == hostname)).scalar_one_or_none()

    def list(self, db: Session) -> list[Node]:
        return list(db.execute(select(Node).order_by(Node.hostname)).scalars().all())

    def create(
        self,
        db: Session,
        *,
        agent_id: int,
        hostname: str,
        platform: str,
        architecture: str,
        cpu_count: int,
        gpu_count: int,
        metadata_json: dict | None,
    ) -> Node:
        node = Node(
            agent_id=agent_id,
            hostname=hostname,
            platform=platform,
            architecture=architecture,
            cpu_count=cpu_count,
            gpu_count=gpu_count,
            metadata_json=metadata_json,
        )
        db.add(node)
        db.flush()
        return node
