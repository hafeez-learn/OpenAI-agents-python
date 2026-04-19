"""Agent persistence - save/load agent configurations to disk."""

import json
import yaml
from dataclasses import dataclass, asdict, is_dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from openai_agents_python.agent import Agent
from openai_agents_python.memory import ConversationMemory, Message
from openai_agents_python.tools import Tool, ToolCollection


@dataclass
class AgentSnapshot:
    """A persisted snapshot of an agent and its state.
    
    Attributes:
        agent: The agent configuration
        memory: Optional conversation memory to restore
        metadata: Additional metadata about the snapshot
        saved_at: When the snapshot was saved
    """
    
    agent: dict[str, Any]
    memory: dict[str, Any] | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    saved_at: str = field(default_factory=lambda: datetime.now().isoformat())


class AgentSerializer:
    """Serialize and deserialize agents to/from various formats."""
    
    @staticmethod
    def agent_to_dict(agent: Agent) -> dict[str, Any]:
        """Convert an agent to a dictionary."""
        return {
            "name": agent.name,
            "instructions": agent.instructions,
            "model": agent.model,
            "temperature": agent.temperature,
        }
    
    @staticmethod
    def dict_to_agent(data: dict[str, Any]) -> Agent:
        """Create an agent from a dictionary."""
        return Agent(
            name=data["name"],
            instructions=data["instructions"],
            model=data.get("model", "gpt-4"),
            temperature=data.get("temperature", 0.7),
        )
    
    @staticmethod
    def memory_to_dict(memory: ConversationMemory) -> dict[str, Any]:
        """Convert conversation memory to a dictionary."""
        return {
            "messages": [m.to_dict() for m in memory.messages],
            "max_messages": memory.max_messages,
        }
    
    @staticmethod
    def dict_to_memory(data: dict[str, Any]) -> ConversationMemory:
        """Create conversation memory from a dictionary."""
        memory = ConversationMemory(max_messages=data.get("max_messages", 100))
        for msg_data in data.get("messages", []):
            memory.messages.append(Message(
                role=msg_data["role"],
                content=msg_data["content"],
                timestamp=datetime.fromisoformat(msg_data["timestamp"]),
                metadata=msg_data.get("metadata", {})
            ))
        return memory
    
    @classmethod
    def snapshot_to_dict(cls, agent: Agent, memory: ConversationMemory | None = None, **metadata) -> dict:
        """Create a complete snapshot dict."""
        snapshot = AgentSnapshot(
            agent=cls.agent_to_dict(agent),
            memory=cls.memory_to_dict(memory) if memory else None,
            metadata=metadata,
        )
        
        result = asdict(snapshot)
        return result
    
    @classmethod
    def dict_to_snapshot(cls, data: dict) -> tuple[Agent, ConversationMemory | None]:
        """Restore from a snapshot dict."""
        agent = cls.dict_to_agent(data["agent"])
        memory = None
        
        if data.get("memory"):
            memory = cls.dict_to_memory(data["memory"])
        
        return agent, memory


class AgentPersistence:
    """Persist agents and their state to disk.
    
    Usage:
        store = AgentPersistence("./agents_data/")
        
        # Save
        store.save(agent, memory, version="1.0")
        
        # Load
        agent, memory = store.load("my_agent")
        
        # List saved agents
        names = store.list_agents()
    """
    
    def __init__(self, base_path: str = "./agent_snapshots/"):
        self.base_path = Path(base_path)
        self.serializer = AgentSerializer()
    
    def _get_agent_path(self, name: str, fmt: str = "json") -> Path:
        """Get the file path for an agent."""
        return self.base_path / f"{name}.{fmt}"
    
    def save(
        self,
        agent: Agent,
        name: str | None = None,
        memory: ConversationMemory | None = None,
        fmt: str = "json",
        **metadata
    ) -> str:
        """Save an agent to disk.
        
        Args:
            agent: Agent to save
            name: Name for the saved file (defaults to agent.name)
            memory: Optional conversation memory to save
            fmt: Format - "json" or "yaml"
            **metadata: Additional metadata to store
            
        Returns:
            Path where the agent was saved
        """
        agent_name = name or agent.name
        path = self._get_agent_path(agent_name, fmt)
        
        self.base_path.mkdir(parents=True, exist_ok=True)
        
        snapshot = self.serializer.snapshot_to_dict(agent, memory, **metadata)
        
        if fmt == "yaml":
            with open(path, 'w') as f:
                yaml.dump(snapshot, f, default_flow_style=False)
        else:
            with open(path, 'w') as f:
                json.dump(snapshot, f, indent=2)
        
        return str(path)
    
    def load(
        self,
        name: str,
        fmt: str = "json"
    ) -> tuple[Agent, ConversationMemory | None] | None:
        """Load an agent from disk.
        
        Args:
            name: Name of the agent to load
            fmt: Format - "json" or "yaml"
            
        Returns:
            Tuple of (Agent, Memory) or None if not found
        """
        path = self._get_agent_path(name, fmt)
        
        if not path.exists():
            return None
        
        if fmt == "yaml":
            with open(path, 'r') as f:
                data = yaml.safe_load(f)
        else:
            with open(path, 'r') as f:
                data = json.load(f)
        
        return self.serializer.dict_to_snapshot(data)
    
    def exists(self, name: str, fmt: str = "json") -> bool:
        """Check if an agent is saved."""
        return self._get_agent_path(name, fmt).exists()
    
    def delete(self, name: str, fmt: str = "json") -> bool:
        """Delete a saved agent.
        
        Returns:
            True if deleted, False if not found
        """
        path = self._get_agent_path(name, fmt)
        if path.exists():
            path.unlink()
            return True
        return False
    
    def list_agents(self, fmt: str = "json") -> list[str]:
        """List all saved agent names.
        
        Returns:
            List of agent names (without file extension)
        """
        if not self.base_path.exists():
            return []
        
        return [
            p.stem for p in self.base_path.iterdir()
            if p.suffix == f".{fmt}" and p.is_file()
        ]
    
    def save_collection(
        self,
        agents: list[Agent],
        collection_name: str,
        memories: dict[str, ConversationMemory] | None = None
    ):
        """Save multiple agents as a collection.
        
        Args:
            agents: List of agents to save
            collection_name: Name for the collection
            memories: Optional dict of agent_name -> memory
        """
        collection_path = self.base_path / f"{collection_name}.collection"
        self.base_path.mkdir(parents=True, exist_ok=True)
        
        collection_data = {
            "name": collection_name,
            "agents": [
                self.serializer.agent_to_dict(agent)
                for agent in agents
            ],
            "saved_at": datetime.now().isoformat()
        }
        
        with open(collection_path, 'w') as f:
            json.dump(collection_data, f, indent=2)
        
        # Save individual agents
        for agent in agents:
            memory = memories.get(agent.name) if memories else None
            self.save(agent, memory=memory)
    
    def load_collection(
        self,
        collection_name: str
    ) -> tuple[list[Agent], dict[str, ConversationMemory]] | None:
        """Load a collection of agents.
        
        Returns:
            Tuple of (agents, memories_dict) or None if not found
        """
        collection_path = self.base_path / f"{collection_name}.collection"
        
        if not collection_path.exists():
            return None
        
        with open(collection_path, 'r') as f:
            collection_data = json.load(f)
        
        agents = []
        memories = {}
        
        for agent_data in collection_data["agents"]:
            agent = self.serializer.dict_to_agent(agent_data)
            agents.append(agent)
            
            # Try to load associated memory
            loaded = self.load(agent.name)
            if loaded and loaded[1]:
                memories[agent.name] = loaded[1]
        
        return agents, memories


class AgentRegistry:
    """In-memory registry of agents with persistence.
    
    Usage:
        registry = AgentRegistry("./agents_data/")
        
        # Register an agent
        registry.register(my_agent)
        
        # Get an agent
        agent = registry.get("my_agent")
        
        # List all
        names = registry.list()
    """
    
    def __init__(self, persistence: AgentPersistence | None = None):
        self._agents: dict[str, Agent] = {}
        self._memories: dict[str, ConversationMemory] = {}
        self._persistence = persistence or AgentPersistence()
    
    def register(
        self,
        agent: Agent,
        memory: ConversationMemory | None = None,
        persist: bool = True
    ):
        """Register an agent."""
        self._agents[agent.name] = agent
        if memory:
            self._memories[agent.name] = memory
        
        if persist:
            self._persistence.save(agent, memory=memory)
    
    def get(self, name: str) -> Agent | None:
        """Get an agent by name."""
        if name in self._agents:
            return self._agents[name]
        
        # Try to load from disk
        loaded = self._persistence.load(name)
        if loaded:
            agent, memory = loaded
            self._agents[name] = agent
            if memory:
                self._memories[name] = memory
            return agent
        
        return None
    
    def get_memory(self, name: str) -> ConversationMemory | None:
        """Get an agent's memory."""
        if name in self._memories:
            return self._memories[name]
        
        # Try to load from disk
        loaded = self._persistence.load(name)
        if loaded and loaded[1]:
            self._memories[name] = loaded[1]
            return loaded[1]
        
        return None
    
    def list(self) -> list[str]:
        """List all registered agent names."""
        # Combine in-memory and on-disk
        in_memory = set(self._agents.keys())
        on_disk = set(self._persistence.list_agents())
        return sorted(list(in_memory | on_disk))
    
    def unregister(self, name: str, delete: bool = True):
        """Unregister an agent."""
        if name in self._agents:
            del self._agents[name]
        if name in self._memories:
            del self._memories[name]
        
        if delete:
            self._persistence.delete(name)
    
    def save_all(self):
        """Save all agents to disk."""
        for agent in self._agents.values():
            memory = self._memories.get(agent.name)
            self._persistence.save(agent, memory=memory)
