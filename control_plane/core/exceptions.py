class DomainError(Exception):
    """Base exception class for domain errors."""
    pass


class NodeNotFoundError(DomainError):
    """Raised when a requested node is not found."""
    pass


class AgentNotFoundError(DomainError):
    """Raised when a requested agent is not found."""
    pass


class AgentNodeMismatchError(DomainError):
    """Raised when a node does not belong to the specified agent."""
    pass
