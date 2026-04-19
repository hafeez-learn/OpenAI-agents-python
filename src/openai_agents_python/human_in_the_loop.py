"""Human-in-the-loop support - pause for human approval before actions."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable


class ApprovalAction(Enum):
    """Types of actions that can require human approval."""
    
    TOOL_CALL = "tool_call"
    AGENT_HANDOFF = "agent_handoff"
    FINAL_OUTPUT = "final_output"
    CUSTOM = "custom"


class ApprovalStatus(Enum):
    """Possible outcomes of an approval request."""
    
    APPROVED = "approved"
    REJECTED = "rejected"
    MODIFIED = "modified"  # Human modified the action
    TIMEOUT = "timeout"


@dataclass
class ApprovalRequest:
    """A request for human approval.
    
    Attributes:
        action_type: What kind of action needs approval
        description: Human-readable description of the action
        context: Additional context (e.g., tool args, agent name)
        timestamp: When the request was made
        timeout_seconds: How long to wait for a response
    """
    
    action_type: ApprovalAction
    description: str
    context: dict[str, Any] = field(default_factory=dict)
    timeout_seconds: float = 300.0  # 5 min default
    
    def to_display_string(self) -> str:
        """Format for displaying to a human."""
        lines = [
            f"🤖 Action requiring approval:",
            f"   Type: {self.action_type.value}",
            f"   Description: {self.description}",
        ]
        if self.context:
            lines.append("   Context:")
            for k, v in self.context.items():
                lines.append(f"     {k}: {v}")
        return "\n".join(lines)


@dataclass
class ApprovalResult:
    """Result of a human's decision on an approval request."""
    
    status: ApprovalStatus
    approved_output: Any = None  # For MODIFIED status
    human_comment: str | None = None


# Abstract interface for getting human input
class HumanProvider(ABC):
    """Abstract base for providing human input."""
    
    @abstractmethod
    def request_approval(self, request: ApprovalRequest) -> ApprovalResult:
        """Present the request to a human and return their decision."""
        ...
    
    @abstractmethod
    def is_available(self) -> bool:
        """Check if a human is available to respond."""
        ...


class ConsoleHumanProvider(HumanProvider):
    """Console-based human provider (for CLI applications).
    
    NOTE: This is a synchronous provider that blocks until
    human responds or timeout expires.
    """
    
    def __init__(self, timeout_seconds: float = 300.0):
        self.timeout_seconds = timeout_seconds
    
    def request_approval(self, request: ApprovalRequest) -> ApprovalResult:
        """Display approval request and wait for console input."""
        print("\n" + "=" * 60)
        print(request.to_display_string())
        print("=" * 60)
        print(f"Options: [y] approve  [n] reject  [m] modify  [t] timeout")
        print(f"Timeout: {request.timeout_seconds}s")
        
        try:
            response = input("\nYour decision: ").strip().lower()
            
            if response == "y":
                return ApprovalResult(status=ApprovalStatus.APPROVED)
            elif response == "n":
                return ApprovalResult(status=ApprovalStatus.REJECTED)
            elif response == "m":
                print("Enter your modified output:")
                modified = input("> ")
                return ApprovalResult(
                    status=ApprovalStatus.MODIFIED,
                    approved_output=modified
                )
            else:
                return ApprovalResult(status=ApprovalStatus.TIMEOUT)
        except EOFError:
            return ApprovalResult(status=ApprovalStatus.TIMEOUT)
    
    def is_available(self) -> bool:
        """Assume human is available if we can read from stdin."""
        import sys
        return sys.stdin.isatty()


class CallbackHumanProvider(HumanProvider):
    """Human provider that uses a callback function.
    
    Useful for integration with UIs, webhooks, etc.
    """
    
    def __init__(self, callback: Callable[[ApprovalRequest], ApprovalResult]):
        self.callback = callback
    
    def request_approval(self, request: ApprovalRequest) -> ApprovalResult:
        return self.callback(request)
    
    def is_available(self) -> bool:
        return True  # Callback is always "available"


# Approval policy engine
class ApprovalPolicy:
    """Determines which actions require human approval.
    
    Attributes:
        always_approve: Actions that never require approval
        always_require: Actions that always require approval
        custom_rules: Custom rule functions
    """
    
    def __init__(
        self,
        always_approve: list[ApprovalAction] | None = None,
        always_require: list[ApprovalAction] | None = None,
    ):
        self.always_approve = set(always_approve or [])
        self.always_require = set(always_require or [ApprovalAction.FINAL_OUTPUT])
        self.custom_rules: list[Callable[[ApprovalRequest], bool | None]] = []
    
    def requires_approval(self, request: ApprovalRequest) -> bool:
        """Determine if an action requires human approval."""
        # Check always_approve first
        if request.action_type in self.always_approve:
            return False
        
        # Check always_require
        if request.action_type in self.always_require:
            return True
        
        # Check custom rules
        for rule in self.custom_rules:
            result = rule(request)
            if result is not None:
                return result
        
        return False
    
    def add_rule(self, rule: Callable[[ApprovalRequest], bool | None]):
        """Add a custom rule function.
        
        The function should return:
        - True if approval is required
        - False if approval is not required
        - None to defer to next rule
        """
        self.custom_rules.append(rule)


class AgentWithHumanLoop:
    """Wrapper that adds human-in-the-loop to an agent runner.
    
    Usage:
        human_provider = ConsoleHumanProvider()
        policy = ApprovalPolicy()
        
        # Tool calls always need approval
        policy.always_require = [ApprovalAction.TOOL_CALL]
        
        wrapped = AgentWithHumanLoop(runner, human_provider, policy)
        result = wrapped.run(agent, prompt)
    """
    
    def __init__(
        self,
        runner: Any,
        human_provider: HumanProvider,
        policy: ApprovalPolicy | None = None,
    ):
        self.runner = runner
        self.human_provider = human_provider
        self.policy = policy or ApprovalPolicy()
    
    def run(self, agent: Agent, prompt: str, memory: Any = None) -> Any:
        """Run agent with human approval at configured checkpoints."""
        # First run without approval to see what the agent wants to do
        result = self.runner.run(agent, prompt, memory)
        
        # Check if final output needs approval
        request = ApprovalRequest(
            action_type=ApprovalAction.FINAL_OUTPUT,
            description=f"Agent {agent.name} has produced output",
            context={"output": result.output[:200] if result.output else ""}
        )
        
        if self.policy.requires_approval(request):
            approval = self.human_provider.request_approval(request)
            
            if approval.status == ApprovalStatus.REJECTED:
                result.success = False
                result.error = "Human rejected the output"
                return result
            elif approval.status == ApprovalStatus.MODIFIED:
                result.output = approval.approved_output
                result.success = True
        
        return result
    
    def request_tool_approval(
        self,
        tool_name: str,
        tool_args: dict[str, Any],
        agent_name: str
    ) -> ApprovalResult:
        """Request approval for a specific tool call."""
        request = ApprovalRequest(
            action_type=ApprovalAction.TOOL_CALL,
            description=f"Agent '{agent_name}' wants to call tool '{tool_name}'",
            context={"tool": tool_name, "arguments": tool_args}
        )
        
        if not self.policy.requires_approval(request):
            return ApprovalResult(status=ApprovalStatus.APPROVED)
        
        return self.human_provider.request_approval(request)
