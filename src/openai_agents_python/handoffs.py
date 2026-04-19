"""Agent handoff system - agents can transfer conversations to other agents."""

from dataclasses import dataclass, field
from typing import Callable


@dataclass
class Handoff:
    """Represents a transfer of control from one agent to another.
    
    Attributes:
        name: Name of the target agent
        description: When/why to transfer to this agent
        agent: Reference to the agent instance
    """
    
    name: str
    description: str
    agent: "Agent" = field(repr=False)
    
    def __hash__(self):
        return hash(self.name)
    
    def __eq__(self, other):
        if isinstance(other, Handoff):
            return self.name == other.name
        return False


@dataclass
class HandoffConfig:
    """Configuration for agent handoffs."""
    
    handoffs: list[Handoff] = field(default_factory=list)
    allow_termination: bool = True
    
    def add(self, handoff: Handoff):
        """Add a handoff to the configuration."""
        self.handoffs.append(handoff)
