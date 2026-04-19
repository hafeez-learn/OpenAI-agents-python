"""Streaming support for real-time agent responses."""

from abc import ABC, abstractmethod
from typing import AsyncIterator


class Stream(ABC):
    """Abstract base class for streaming responses."""
    
    @abstractmethod
    def __aiter__(self) -> AsyncIterator[str]:
        """Yield string chunks as they arrive."""
        ...
    
    async def collect(self) -> str:
        """Collect all chunks into a single string."""
        result = ""
        async for chunk in self:
            result += chunk
        return result


class AgentStream(Stream):
    """Stream for agent responses."""
    
    def __init__(self, chunks: AsyncIterator[str] | None = None):
        self._chunks = chunks or self._empty()
    
    async def _empty(self) -> AsyncIterator[str]:
        return
        yield  # type: ignore
    
    def __aiter__(self) -> AsyncIterator[str]:
        return self._chunks.__aiter__()
