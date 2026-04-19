"""Memory system for maintaining conversation context."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class Message:
    """A single message in the conversation history."""
    
    role: str  # "user", "assistant", "system", "tool"
    content: str
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> dict:
        return {
            "role": self.role,
            "content": self.content,
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata
        }


@dataclass
class ConversationMemory:
    """Manages conversation history for an agent or agent system."""
    
    messages: list[Message] = field(default_factory=list)
    max_messages: int = 100
    
    def add(self, role: str, content: str, metadata: dict[str, Any] | None = None):
        """Add a message to the conversation history."""
        msg = Message(
            role=role,
            content=content,
            metadata=metadata or {}
        )
        self.messages.append(msg)
        
        # Trim if exceeds max
        if len(self.messages) > self.max_messages:
            self.messages = self.messages[-self.max_messages:]
    
    def add_user(self, content: str, metadata: dict[str, Any] | None = None):
        """Add a user message."""
        self.add("user", content, metadata)
    
    def add_assistant(self, content: str, metadata: dict[str, Any] | None = None):
        """Add an assistant message."""
        self.add("assistant", content, metadata)
    
    def add_system(self, content: str, metadata: dict[str, Any] | None = None):
        """Add a system message."""
        self.add("system", content, metadata)
    
    def add_tool(self, content: str, metadata: dict[str, Any] | None = None):
        """Add a tool result message."""
        self.add("tool", content, metadata)
    
    def get_messages(self) -> list[Message]:
        """Get all messages."""
        return self.messages.copy()
    
    def clear(self):
        """Clear all messages."""
        self.messages.clear()
    
    def get_openai_format(self) -> list[dict[str, str]]:
        """Convert to OpenAI chat format."""
        return [{"role": m.role, "content": m.content} for m in self.messages]
    
    def __len__(self) -> int:
        return len(self.messages)
