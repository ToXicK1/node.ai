from sqlalchemy import select
from sqlalchemy.orm import Session

from control_plane.models.agent import Agent


class AgentRepository:
    def get(self, db: Session, agent_id: int) -> Agent | None:
        return db.get(Agent, agent_id)

    def get_by_name(self, db: Session, name: str) -> Agent | None:
        return db.execute(
            select(Agent).where(Agent.name == name)
        ).scalar_one_or_none()

    def get_by_name_version(self, db: Session, name: str, version: str) -> Agent | None:
        return db.execute(
            select(Agent).where(Agent.name == name, Agent.version == version)
        ).scalar_one_or_none()

    def create(self, db: Session, name: str, version: str) -> Agent:
        agent = Agent(name=name, version=version)
        db.add(agent)
        db.flush()
        return agent

