"""Tools system for extending agent capabilities."""

from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class Tool:
    """A tool that an agent can use to perform actions.
    
    Attributes:
        name: Unique identifier for the tool
        description: What the tool does (used for LLM tool selection)
        function: The actual function to call
        parameters: JSON schema for the function parameters
    """
    
    name: str
    description: str
    function: Callable[..., Any]
    parameters: dict[str, Any] = field(default_factory=dict)
    
    def __call__(self, **kwargs) -> Any:
        """Execute the tool with given arguments."""
        return self.function(**kwargs)


@dataclass
class ToolResult:
    """Result from a tool execution."""
    
    tool: Tool
    output: Any
    error: str | None = None
    success: bool = True


class ToolCollection:
    """Manages a collection of tools available to an agent."""
    
    def __init__(self, tools: list[Tool] | None = None):
        self._tools: dict[str, Tool] = {}
        if tools:
            for tool in tools:
                self.add(tool)
    
    def add(self, tool: Tool):
        """Add a tool to the collection."""
        self._tools[tool.name] = tool
    
    def get(self, name: str) -> Tool | None:
        """Get a tool by name."""
        return self._tools.get(name)
    
    def execute(self, name: str, **kwargs) -> ToolResult:
        """Execute a tool by name."""
        tool = self.get(name)
        if tool is None:
            return ToolResult(
                tool=Tool(name=name, description="", function=lambda: None),
                output=None,
                error=f"Tool '{name}' not found",
                success=False
            )
        try:
            result = tool(**kwargs)
            return ToolResult(tool=tool, output=result)
        except Exception as e:
            return ToolResult(tool=tool, output=None, error=str(e), success=False)
    
    def list_tools(self) -> list[Tool]:
        """List all available tools."""
        return list(self._tools.values())
    
    def __len__(self) -> int:
        return len(self._tools)
    
    def __contains__(self, name: str) -> bool:
        return name in self._tools
