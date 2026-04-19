"""Agents as tools - use an agent as a callable tool inside another agent."""

from dataclasses import dataclass, field
from typing import Any

from openai_agents_python.agent import Agent
from openai_agents_python.tools import Tool, ToolResult


@dataclass
class AgentAsToolConfig:
    """Configuration for using an agent as a tool.
    
    Attributes:
        agent: The agent to use as a tool
        description: Description shown to the LLM for tool selection
        input_schema: JSON schema for the tool input
        result_extractor: Optional function to extract a string from agent result
    """
    
    agent: Agent
    description: str = ""
    input_schema: dict[str, Any] = field(default_factory=dict)
    result_extractor: callable | None = None
    
    def __post_init__(self):
        if not self.description:
            self.description = f"Use the {self.agent.name} agent to: {self.agent.instructions[:100]}..."


class AgentAsTool(Tool):
    """A tool backed by an agent.
    
    Allows an agent to be called as a tool from within another agent,
    enabling more dynamic delegation than handoffs.
    """
    
    def __init__(
        self,
        config: AgentAsToolConfig,
        runner: Any | None = None  # AgentRunner
    ):
        # Build the tool description
        input_schema = config.input_schema or {
            "type": "object",
            "properties": {
                "task": {
                    "type": "string",
                    "description": "The task to give to this agent"
                }
            },
            "required": ["task"]
        }
        
        super().__init__(
            name=config.agent.name,
            description=config.description,
            function=self._execute,
            parameters=input_schema
        )
        self.config = config
        self._runner = runner
    
    def _execute(self, task: str, **kwargs) -> str:
        """Execute the underlying agent with the given task."""
        if self._runner is None:
            return f"Error: No runner configured for agent tool {self.config.agent.name}"
        
        result = self._runner.run(self.config.agent, task)
        
        if not result.success:
            return f"Agent error: {result.error}"
        
        # Extract result if configured
        if self.config.result_extractor:
            return self.config.result_extractor(result.output)
        
        return result.output
    
    def __call__(self, task: str, **kwargs) -> ToolResult:
        """Execute the agent tool and return a ToolResult."""
        try:
            output = self._execute(task, **kwargs)
            return ToolResult(tool=self, output=output, success=True)
        except Exception as e:
            return ToolResult(tool=self, output=None, error=str(e), success=False)


class AgentToolCollection:
    """A collection of agents presented as tools.
    
    Allows multiple agents to be used as tools by a single orchestrator agent.
    """
    
    def __init__(self, configs: list[AgentAsToolConfig] | None = None):
        self._tools: dict[str, AgentAsTool] = {}
        if configs:
            for config in configs:
                self.add_config(config)
    
    def add_config(self, config: AgentAsToolConfig, runner: Any | None = None):
        """Add an agent as a tool."""
        tool = AgentAsTool(config, runner)
        self._tools[tool.name] = tool
    
    def add_agent(self, agent: Agent, description: str = "", runner: Any | None = None):
        """Convenience method to add an agent directly."""
        config = AgentAsToolConfig(agent=agent, description=description)
        self.add_config(config, runner)
    
    def get(self, name: str) -> AgentAsTool | None:
        """Get an agent tool by name."""
        return self._tools.get(name)
    
    def to_tool_collection(self) -> "ToolCollection":
        """Convert to a standard ToolCollection."""
        from openai_agents_python.tools import ToolCollection
        tc = ToolCollection()
        for tool in self._tools.values():
            tc.add(tool)
        return tc
    
    def list_names(self) -> list[str]:
        """List all agent tool names."""
        return list(self._tools.keys())
    
    def __len__(self) -> int:
        return len(self._tools)
    
    def __contains__(self, name: str) -> bool:
        return name in self._tools
