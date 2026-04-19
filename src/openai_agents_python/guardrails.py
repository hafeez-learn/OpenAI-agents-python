"""Guardrails for input validation and safety."""

from dataclasses import dataclass
from typing import Any, Callable


@dataclass
class GuardrailResult:
    """Result of a guardrail check."""
    
    passed: bool
    message: str | None = None


GuardrailFn = Callable[[str], GuardrailResult]


@dataclass
class InputGuardrail:
    """A guardrail that validates user input before it reaches an agent.
    
    Attributes:
        name: Unique identifier for this guardrail
        check: Function that validates input and returns GuardrailResult
    """
    
    name: str
    check: GuardrailFn
    
    def __call__(self, input_text: str) -> GuardrailResult:
        """Execute the guardrail check."""
        return self.check(input_text)


@dataclass
class OutputGuardrail:
    """A guardrail that validates agent output before returning.
    
    Attributes:
        name: Unique identifier for this guardrail
        check: Function that validates output and returns GuardrailResult
    """
    
    name: str
    check: GuardrailFn
    
    def __call__(self, output_text: str) -> GuardrailResult:
        """Execute the guardrail check."""
        return self.check(output_text)


class GuardrailConfig:
    """Manages guardrails for an agent."""
    
    def __init__(self):
        self.input_guardrails: list[InputGuardrail] = []
        self.output_guardrails: list[OutputGuardrail] = []
    
    def add_input(self, guardrail: InputGuardrail):
        """Add an input guardrail."""
        self.input_guardrails.append(guardrail)
    
    def add_output(self, guardrail: OutputGuardrail):
        """Add an output guardrail."""
        self.output_guardrails.append(guardrail)
    
    def validate_input(self, input_text: str) -> tuple[bool, list[str]]:
        """Validate input against all guardrails.
        
        Returns:
            Tuple of (all_passed, list_of_failure_messages)
        """
        failures = []
        for rail in self.input_guardrails:
            result = rail.check(input_text)
            if not result.passed and result.message:
                failures.append(result.message)
        return len(failures) == 0, failures
    
    def validate_output(self, output_text: str) -> tuple[bool, list[str]]:
        """Validate output against all guardrails."""
        failures = []
        for rail in self.output_guardrails:
            result = rail.check(output_text)
            if not result.passed and result.message:
                failures.append(result.message)
        return len(failures) == 0, failures
