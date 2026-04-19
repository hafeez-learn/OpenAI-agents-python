"""OpenAI Agents Python - A lightweight multi-agent framework."""

__version__ = "0.3.0"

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
    "__version__",
]
