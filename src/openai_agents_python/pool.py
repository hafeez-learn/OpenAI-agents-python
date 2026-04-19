"""Agent pooling for load balancing across multiple agent instances."""

from dataclasses import dataclass, field
from typing import Any
import asyncio

from openai_agents_python.agent import Agent


@dataclass
class PoolConfig:
    """Configuration for agent pool behavior."""
    
    min_size: int = 1
    max_size: int = 10
    max_queue_size: int = 100
    timeout_seconds: float = 30.0


@dataclass
class PooledAgent:
    """A single agent instance in the pool."""
    
    agent: Agent
    busy: bool = False
    total_runs: int = 0
    failed_runs: int = 0
    
    def start_run(self):
        """Mark agent as busy."""
        self.busy = True
        self.total_runs += 1
    
    def end_run(self, success: bool = True):
        """Mark agent as available."""
        self.busy = False
        if not success:
            self.failed_runs += 1
    
    @property
    def failure_rate(self) -> float:
        """Calculate failure rate."""
        if self.total_runs == 0:
            return 0.0
        return self.failed_runs / self.total_runs


class AgentPool:
    """Pool of agent instances for load balancing.
    
    Distributes work across multiple identical agent instances
    to handle concurrent requests.
    """
    
    def __init__(
        self,
        agent_template: Agent,
        size: int = 3,
        config: PoolConfig | None = None
    ):
        self.agent_template = agent_template
        self.size = size
        self.config = config or PoolConfig()
        self._agents: list[PooledAgent] = []
        self._queue: asyncio.Queue = asyncio.Queue(maxsize=config.max_queue_size if config else 100)
        self._lock = asyncio.Lock()
        
        # Initialize pool
        for _ in range(min(size, self.config.max_size)):
            self._agents.append(PooledAgent(agent=agent_template))
    
    def _find_available(self) -> PooledAgent | None:
        """Find an available agent using least-busy strategy."""
        available = [a for a in self._agents if not a.busy]
        if not available:
            return None
        # Return least busy (lowest failure rate, then fewest total runs)
        return min(available, key=lambda a: (a.failure_rate, a.total_runs))
    
    async def acquire(self, timeout: float | None = None) -> PooledAgent | None:
        """Acquire an available agent from the pool.
        
        Returns None if no agent available within timeout.
        """
        deadline = asyncio.get_event_loop().time() + (timeout or self.config.timeout_seconds)
        
        while asyncio.get_event_loop().time() < deadline:
            async with self._lock:
                agent = self._find_available()
                if agent:
                    agent.start_run()
                    return agent
            
            # Wait before retrying
            await asyncio.sleep(0.1)
        
        return None
    
    def release(self, agent: PooledAgent, success: bool = True):
        """Release an agent back to the pool."""
        agent.end_run(success)
    
    async def run_with_pool(
        self,
        prompt: str,
        runner: Any,
        timeout: float | None = None
    ) -> tuple[bool, Any]:
        """Run a prompt using the agent pool.
        
        Returns:
            Tuple of (success, result_or_error)
        """
        pooled_agent = await self.acquire(timeout)
        if pooled_agent is None:
            return False, "Timeout: No agent available"
        
        try:
            result = runner.run(pooled_agent.agent, prompt)
            self.release(pooled_agent, result.success)
            return result.success, result
        except Exception as e:
            self.release(pooled_agent, success=False)
            return False, str(e)
    
    @property
    def stats(self) -> dict[str, Any]:
        """Get pool statistics."""
        return {
            "size": len(self._agents),
            "busy": sum(1 for a in self._agents if a.busy),
            "available": sum(1 for a in self._agents if not a.busy),
            "total_runs": sum(a.total_runs for a in self._agents),
            "total_failures": sum(a.failed_runs for a in self._agents),
            "avg_failure_rate": sum(a.failure_rate for a in self._agents) / len(self._agents) if self._agents else 0
        }
    
    def __repr__(self) -> str:
        return f"AgentPool(template={self.agent_template.name!r}, size={self.size})"
