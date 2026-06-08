import platform
import socket

import psutil
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.node import Node


class NodeService:
    def get_or_create_current_node(self, db: Session) -> Node:
        settings = get_settings()
        hostname = settings.node_name or socket.gethostname()
        node = db.execute(select(Node).where(Node.hostname == hostname)).scalar_one_or_none()
        if node:
            return node

        node = Node(
            hostname=hostname,
            platform=platform.platform(),
            architecture=platform.machine(),
            cpu_count=psutil.cpu_count(logical=True) or 0,
        )
        db.add(node)
        db.commit()
        db.refresh(node)
        return node
