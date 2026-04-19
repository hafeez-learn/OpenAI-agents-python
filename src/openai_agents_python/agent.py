"""Agent implementation for OpenAI Agents Python."""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Agent:
    """Represents an AI agent with a specific role and capabilities.
    
    Attributes:
        name: Unique identifier for the agent
        instructions: System instructions defining the agent's role and behavior
        model: OpenAI model to use (defaults to gpt-4)
        tools: List of tools the agent can use
        temperature: Sampling temperature for generation
    """
    
    name: str
    instructions: str
    model: str = "gpt-4"
    tools: list[Any] = field(default_factory=list)
    temperature: float = 0.7
    
    def __post_init__(self):
        """Validate agent configuration."""
        if not self.name:
            raise ValueError("Agent name is required")
        if not self.instructions:
            raise ValueError("Agent instructions are required")
    
    def __repr__(self) -> str:
        return f"Agent(name={self.name!r}, model={self.model!r})"
