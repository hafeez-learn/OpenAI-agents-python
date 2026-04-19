"""Multi-agent orchestration system."""

from dataclasses import dataclass, field
from typing import Any

from openai_agents_python.agent import Agent


@dataclass
class MultiAgentSystem:
    """Coordinates multiple agents to work together on tasks.
    
    Attributes:
        agents: List of agents in the system
        max_turns: Maximum number of agent-to-agent turns before stopping
        default_agent: Agent to handle requests (defaults to first agent)
    """
    
    agents: list[Agent]
    max_turns: int = 10
    default_agent: Agent | None = None
    
    def __post_init__(self):
        """Initialize the multi-agent system."""
        if not self.agents:
            raise ValueError("At least one agent is required")
        if self.default_agent is None:
            self.default_agent = self.agents[0]
    
    def get_agent(self, name: str) -> Agent | None:
        """Get an agent by name."""
        for agent in self.agents:
            if agent.name == name:
                return agent
        return None
    
    def run(self, task: str, initial_agent: str | None = None) -> str:
        """Execute a task using the agent system.
        
        Args:
            task: The task to be performed
            initial_agent: Name of agent to start with (uses default if None)
        
        Returns:
            The final response from the agent system
        """
        agent = self.get_agent(initial_agent) if initial_agent else self.default_agent
        if agent is None:
            raise ValueError("No agent available to handle the task")
        
        # Simple implementation - in production this would orchestrate
        # agent handoffs and maintain conversation context
        return f"[{agent.name}] Processed: {task}"
    
    def __repr__(self) -> str:
        return f"MultiAgentSystem(agents={len(self.agents)}, max_turns={self.max_turns})"
