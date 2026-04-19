"""Error handling, retries, and result validation."""

import time
from dataclasses import dataclass
from typing import Any, Callable

from openai_agents_python.agent import Agent


@dataclass
class RetryConfig:
    """Configuration for retry behavior."""
    
    max_attempts: int = 3
    initial_delay: float = 1.0
    backoff_multiplier: float = 2.0
    max_delay: float = 60.0
    
    def get_delay(self, attempt: int) -> float:
        """Calculate delay for given attempt number."""
        delay = self.initial_delay * (self.backoff_multiplier ** (attempt - 1))
        return min(delay, self.max_delay)


@dataclass
class ValidationRule:
    """A rule for validating agent outputs."""
    
    name: str
    check: Callable[[str], bool]
    error_message: str


@dataclass
class ValidationResult:
    """Result of validating an output."""
    
    passed: bool
    rule_name: str | None = None
    message: str | None = None


class ResultValidator:
    """Validates agent outputs against a set of rules."""
    
    def __init__(self, rules: list[ValidationRule] | None = None):
        self.rules = rules or []
    
    def add_rule(self, rule: ValidationRule):
        """Add a validation rule."""
        self.rules.append(rule)
    
    def validate(self, output: str) -> tuple[bool, list[str]]:
        """Validate output against all rules.
        
        Returns:
            Tuple of (all_passed, list_of_failure_messages)
        """
        failures = []
        for rule in self.rules:
            try:
                if not rule.check(output):
                    failures.append(f"{rule.name}: {rule.error_message}")
            except Exception as e:
                failures.append(f"{rule.name}: Validation error - {e}")
        return len(failures) == 0, failures


class AgentWithRetry:
    """Wrapper that adds retry logic to an agent runner."""
    
    def __init__(
        self,
        runner: Any,
        retry_config: RetryConfig | None = None,
        validator: ResultValidator | None = None
    ):
        self.runner = runner
        self.retry_config = retry_config or RetryConfig()
        self.validator = validator
    
    def run(self, agent: Agent, prompt: str, memory: Any = None) -> Any:
        """Run with automatic retries and validation.
        
        Returns RunResult on success, or last failure after exhausting retries.
        """
        last_result = None
        
        for attempt in range(1, self.retry_config.max_attempts + 1):
            result = self.runner.run(agent, prompt, memory)
            
            if result.success:
                # Validate if validator provided
                if self.validator:
                    passed, failures = self.validator.validate(result.output)
                    if not passed:
                        if attempt < self.retry_config.max_attempts:
                            delay = self.retry_config.get_delay(attempt)
                            time.sleep(delay)
                            continue
                        result.success = False
                        result.error = f"Validation failed: {'; '.join(failures)}"
                        return result
                return result
            
            # Failed - retry if attempts remain
            if attempt < self.retry_config.max_attempts:
                delay = self.retry_config.get_delay(attempt)
                time.sleep(delay)
            
            last_result = result
        
        return last_result or result


# Common validation rules
class ValidationRules:
    """Pre-built validation rules for common checks."""
    
    @staticmethod
    def min_length(min_chars: int) -> ValidationRule:
        """Output must be at least min_chars long."""
        return ValidationRule(
            name="min_length",
            check=lambda s: len(s) >= min_chars,
            error_message=f"Output too short (minimum {min_chars} characters)"
        )
    
    @staticmethod
    def max_length(max_chars: int) -> ValidationRule:
        """Output must be at most max_chars long."""
        return ValidationRule(
            name="max_length",
            check=lambda s: len(s) <= max_chars,
            error_message=f"Output too long (maximum {max_chars} characters)"
        )
    
    @staticmethod
    def not_empty() -> ValidationRule:
        """Output must not be empty."""
        return ValidationRule(
            name="not_empty",
            check=lambda s: len(s.strip()) > 0,
            error_message="Output is empty"
        )
    
    @staticmethod
    def contains(keyword: str) -> ValidationRule:
        """Output must contain the given keyword."""
        return ValidationRule(
            name=f"contains_{keyword}",
            check=lambda s: keyword.lower() in s.lower(),
            error_message=f"Output must contain '{keyword}'"
        )
    
    @staticmethod
    def matches_pattern(pattern: str) -> ValidationRule:
        """Output must match the given regex pattern."""
        import re
        return ValidationRule(
            name="matches_pattern",
            check=lambda s: bool(re.search(pattern, s)),
            error_message=f"Output must match pattern: {pattern}"
        )
