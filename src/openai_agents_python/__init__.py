"""OpenAI Agents Python - A lightweight multi-agent framework."""

__version__ = "0.5.0"

from openai_agents_python.agent import Agent
from openai_agents_python.multi_agent import MultiAgentSystem
from openai_agents_python.handoffs import Handoff, HandoffConfig
from openai_agents_python.streaming import Stream, AgentStream
from openai_agents_python.guardrails import (
    GuardrailResult,
    InputGuardrail,
    OutputGuardrail,
    GuardrailConfig
)
from openai_agents_python.tools import Tool, ToolResult, ToolCollection
from openai_agents_python.memory import Message, ConversationMemory
from openai_agents_python.openai_runner import AgentRunner, RunResult, ParallelRunner
from openai_agents_python.workflows import (
    WorkflowStep,
    WorkflowResult,
    SequentialWorkflow,
    ConditionalWorkflow
)
from openai_agents_python.errors import (
    RetryConfig,
    ValidationRule,
    ValidationResult,
    ResultValidator,
    AgentWithRetry,
    ValidationRules
)
from openai_agents_python.outputs import (
    StructuredOutput,
    OutputParser,
    JsonParser,
    PydanticParser,
    MarkdownParser,
    StructuredAgentConfig
)
from openai_agents_python.tracing import (
    RunStatus,
    Span,
    Trace,
    TraceCollector,
    get_collector
)
from openai_agents_python.prompts import (
    PromptTemplate,
    AgentTemplates,
    TemplateRegistry
)
from openai_agents_python.pool import (
    PoolConfig,
    PooledAgent,
    AgentPool
)
from openai_agents_python.agent_as_tool import (
    AgentAsToolConfig,
    AgentAsTool,
    AgentToolCollection
)
from openai_agents_python.human_in_the_loop import (
    ApprovalAction,
    ApprovalStatus,
    ApprovalRequest,
    ApprovalResult,
    HumanProvider,
    ConsoleHumanProvider,
    CallbackHumanProvider,
    ApprovalPolicy,
    AgentWithHumanLoop
)
from openai_agents_python.mcp_client import (
    MCPServerConfig,
    MCPClient,
    MCPToolCollection,
    MCPMultiServerConfig,
    MCPMultiClient
)

__all__ = [
    # Core
    "Agent",
    "MultiAgentSystem",
    # Handoffs
    "Handoff",
    "HandoffConfig",
    # Streaming
    "Stream",
    "AgentStream",
    # Guardrails
    "GuardrailResult",
    "InputGuardrail",
    "OutputGuardrail",
    "GuardrailConfig",
    # Tools
    "Tool",
    "ToolResult",
    "ToolCollection",
    # Memory
    "Message",
    "ConversationMemory",
    # OpenAI Runner
    "AgentRunner",
    "RunResult",
    "ParallelRunner",
    # Workflows
    "WorkflowStep",
    "WorkflowResult",
    "SequentialWorkflow",
    "ConditionalWorkflow",
    # Error Handling
    "RetryConfig",
    "ValidationRule",
    "ValidationResult",
    "ResultValidator",
    "AgentWithRetry",
    "ValidationRules",
    # Structured Outputs
    "StructuredOutput",
    "OutputParser",
    "JsonParser",
    "PydanticParser",
    "MarkdownParser",
    "StructuredAgentConfig",
    # Tracing
    "RunStatus",
    "Span",
    "Trace",
    "TraceCollector",
    "get_collector",
    # Prompt Templates
    "PromptTemplate",
    "AgentTemplates",
    "TemplateRegistry",
    # Agent Pool
    "PoolConfig",
    "PooledAgent",
    "AgentPool",
    # Agents as Tools
    "AgentAsToolConfig",
    "AgentAsTool",
    "AgentToolCollection",
    # Human in the Loop
    "ApprovalAction",
    "ApprovalStatus",
    "ApprovalRequest",
    "ApprovalResult",
    "HumanProvider",
    "ConsoleHumanProvider",
    "CallbackHumanProvider",
    "ApprovalPolicy",
    "AgentWithHumanLoop",
    # MCP Client
    "MCPServerConfig",
    "MCPClient",
    "MCPToolCollection",
    "MCPMultiServerConfig",
    "MCPMultiClient",
    "__version__",
]
