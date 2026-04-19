"""Workflow system for chaining agents in pipelines."""

from dataclasses import dataclass
from typing import Any, Callable

from openai_agents_python.agent import Agent


@dataclass
class WorkflowStep:
    """A single step in a workflow.
    
    Attributes:
        name: Step identifier
        agent: Agent to use for this step
        description: What this step does
        transform_output: Optional function to transform the output before next step
    """
    
    name: str
    agent: Agent
    description: str = ""
    transform_output: Callable[[str], str] | None = None


@dataclass
class WorkflowResult:
    """Result from a workflow execution."""
    
    steps: list[dict[str, Any]]
    final_output: str
    success: bool
    error: str | None = None
    
    def get_step_output(self, step_name: str) -> str | None:
        """Get output from a specific step."""
        for step in self.steps:
            if step.get("name") == step_name:
                return step.get("output")
        return None


class SequentialWorkflow:
    """Executes workflow steps sequentially, passing output to next step."""
    
    def __init__(self, name: str, steps: list[WorkflowStep] | None = None):
        self.name = name
        self.steps: list[WorkflowStep] = steps or []
    
    def add_step(self, step: WorkflowStep):
        """Add a step to the workflow."""
        self.steps.append(step)
    
    def execute(self, initial_input: str, runner: Any) -> WorkflowResult:
        """Execute the workflow.
        
        Args:
            initial_input: Input for the first step
            runner: AgentRunner instance to execute agents
        
        Returns:
            WorkflowResult with all step outputs
        """
        results = []
        current_input = initial_input
        
        for step in self.steps:
            # Run the agent
            run_result = runner.run(step.agent, current_input)
            
            if not run_result.success:
                return WorkflowResult(
                    steps=results,
                    final_output=current_input,
                    success=False,
                    error=f"Step '{step.name}' failed: {run_result.error}"
                )
            
            output = run_result.output
            
            # Apply transform if provided
            if step.transform_output:
                output = step.transform_output(output)
            
            results.append({
                "name": step.name,
                "agent": step.agent.name,
                "input": current_input,
                "output": output,
            })
            
            current_input = output
        
        return WorkflowResult(
            steps=results,
            final_output=current_input,
            success=True
        )
    
    def __repr__(self) -> str:
        return f"SequentialWorkflow(name={self.name!r}, steps={len(self.steps)})"


class ConditionalWorkflow:
    """Route to different agents based on output or conditions."""
    
    def __init__(self, name: str):
        self.name = name
        self.routes: dict[str, tuple[Agent, Callable[[str], bool]]] = {}
        self.default_route: Agent | None = None
    
    def add_route(
        self,
        condition_name: str,
        agent: Agent,
        condition: Callable[[str], bool]
    ):
        """Add a conditional route.
        
        Args:
            condition_name: Name for this route
            agent: Agent to route to
            condition: Function that returns True when this route should be taken
        """
        self.routes[condition_name] = (agent, condition)
    
    def set_default(self, agent: Agent):
        """Set the default route when no conditions match."""
        self.default_route = agent
    
    def execute(self, input_text: str, runner: Any) -> tuple[str, str]:
        """Execute conditional routing.
        
        Returns:
            Tuple of (route_name, output)
        """
        for route_name, (agent, condition) in self.routes.items():
            if condition(input_text):
                result = runner.run(agent, input_text)
                return route_name, result.output
        
        if self.default_route:
            result = runner.run(self.default_route, input_text)
            return "default", result.output
        
        return "none", input_text
