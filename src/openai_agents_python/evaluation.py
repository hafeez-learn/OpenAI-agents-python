"""Evaluation harness for testing agents against benchmarks."""

import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable
from dataclasses import dataclass

from openai_agents_python.agent import Agent
from openai_agents_python.openai_runner import AgentRunner, RunResult


@dataclass
class TestCase:
    """A single test case for evaluation.
    
    Attributes:
        name: Test case name
        prompt: Input prompt to give to the agent
        expected: Expected output or validation function
        metadata: Additional test metadata
    """
    
    name: str
    prompt: str
    expected: str | Callable[[str], bool] | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class EvaluationResult:
    """Result of evaluating a single test case.
    
    Attributes:
        test_name: Name of the test
        passed: Whether the test passed
        output: Agent's actual output
        expected: Expected output (if known)
        error: Error message if test failed
        duration_ms: How long the test took
        timestamp: When the test was run
    """
    
    test_name: str
    passed: bool
    output: str
    expected: str | None = None
    error: str | None = None
    duration_ms: float | None = None
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class EvaluationReport:
    """Complete evaluation report for an agent.
    
    Attributes:
        agent_name: Name of the agent evaluated
        total_tests: Total number of tests
        passed: Number of tests passed
        failed: Number of tests failed
        results: Individual test results
        started_at: When evaluation started
        completed_at: When evaluation completed
    """
    
    agent_name: str
    total_tests: int
    passed: int = 0
    failed: int = 0
    results: list[EvaluationResult] = field(default_factory=list)
    started_at: str = field(default_factory=lambda: datetime.now().isoformat())
    completed_at: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    
    @property
    def pass_rate(self) -> float:
        if self.total_tests == 0:
            return 0.0
        return self.passed / self.total_tests
    
    def to_dict(self) -> dict:
        return {
            "agent_name": self.agent_name,
            "total_tests": self.total_tests,
            "passed": self.passed,
            "failed": self.failed,
            "pass_rate": self.pass_rate,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "results": [
                {
                    "test_name": r.test_name,
                    "passed": r.passed,
                    "output": r.output[:200] if r.output else "",
                    "expected": r.expected[:200] if r.expected else None,
                    "error": r.error,
                    "duration_ms": r.duration_ms,
                }
                for r in self.results
            ],
            "metadata": self.metadata,
        }
    
    def summary(self) -> str:
        """Get a human-readable summary."""
        lines = [
            f"Evaluation Report: {self.agent_name}",
            "=" * 50,
            f"Total Tests: {self.total_tests}",
            f"Passed: {self.passed}",
            f"Failed: {self.failed}",
            f"Pass Rate: {self.pass_rate:.1%}",
            "",
            "Failed Tests:",
        ]
        
        for r in self.results:
            if not r.passed:
                lines.append(f"  ❌ {r.test_name}: {r.error or 'Failed validation'}")
        
        return "\n".join(lines)


class Validator(ABC):
    """Abstract base class for output validators."""
    
    @abstractmethod
    def validate(self, output: str, expected: Any) -> tuple[bool, str]:
        """Validate output against expected.
        
        Returns:
            Tuple of (passed, error_message)
        """
        ...


class ExactMatchValidator(Validator):
    """Exact string match validator."""
    
    def validate(self, output: str, expected: Any) -> tuple[bool, str]:
        if output.strip() == expected.strip():
            return True, ""
        return False, f"Output does not match expected:\nExpected: {expected}\nGot: {output}"


class ContainsValidator(Validator):
    """Validator that checks if output contains expected substring."""
    
    def validate(self, output: str, expected: Any) -> tuple[bool, str]:
        if expected in output:
            return True, ""
        return False, f"Output does not contain expected substring: {expected}"


class RegexValidator(Validator):
    """Validator that checks if output matches a regex pattern."""
    
    def __init__(self, pattern: str, flags: int = 0):
        import re
        self.pattern = re.compile(pattern, flags)
    
    def validate(self, output: str, expected: Any) -> tuple[bool, str]:
        if self.pattern.search(output):
            return True, ""
        return False, f"Output does not match pattern: {self.pattern.pattern}"


class FunctionValidator(Validator):
    """Validator that uses a custom function."""
    
    def __init__(self, fn: Callable[[str], tuple[bool, str]]):
        self.fn = fn
    
    def validate(self, output: str, expected: Any) -> tuple[bool, str]:
        return self.fn(output)


class Evaluator:
    """Evaluate agents against test cases.
    
    Usage:
        runner = AgentRunner()
        evaluator = Evaluator(runner)
        
        test_suite = [
            TestCase(name="greet", prompt="Say hello", expected="hello"),
            TestCase(name="farewell", prompt="Say goodbye", expected="goodbye"),
        ]
        
        report = evaluator.evaluate(agent, test_suite)
        
        print(report.summary())
    """
    
    def __init__(
        self,
        runner: AgentRunner | None = None,
        validator: Validator | None = None
    ):
        self.runner = runner or AgentRunner()
        self.validator = validator or ContainsValidator()
    
    def evaluate(
        self,
        agent: Agent,
        test_cases: list[TestCase],
        stop_on_first_failure: bool = False
    ) -> EvaluationReport:
        """Evaluate an agent against a suite of test cases.
        
        Args:
            agent: Agent to evaluate
            test_cases: List of test cases
            stop_on_first_failure: Stop after first failed test
            
        Returns:
            EvaluationReport with all results
        """
        report = EvaluationReport(
            agent_name=agent.name,
            total_tests=len(test_cases)
        )
        
        for test in test_cases:
            result = self._run_test(agent, test)
            report.results.append(result)
            
            if result.passed:
                report.passed += 1
            else:
                report.failed += 1
            
            if not result.passed and stop_on_first_failure:
                break
        
        report.completed_at = datetime.now().isoformat()
        return report
    
    def _run_test(self, agent: Agent, test: TestCase) -> EvaluationResult:
        """Run a single test case."""
        import time
        
        start_time = time.time()
        
        try:
            result = self.runner.run(agent, test.prompt)
            duration_ms = (time.time() - start_time) * 1000
            
            # Validate output
            passed, error = self._validate_output(result.output, test.expected)
            
            return EvaluationResult(
                test_name=test.name,
                passed=passed,
                output=result.output,
                expected=str(test.expected) if test.expected else None,
                error=error if not passed else None,
                duration_ms=duration_ms,
            )
        
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            return EvaluationResult(
                test_name=test.name,
                passed=False,
                output="",
                expected=str(test.expected) if test.expected else None,
                error=str(e),
                duration_ms=duration_ms,
            )
    
    def _validate_output(
        self,
        output: str,
        expected: Any
    ) -> tuple[bool, str]:
        """Validate output against expected."""
        if expected is None:
            return True, ""  # No validation
        
        if callable(expected) and not isinstance(expected, str):
            # It's a function validator
            try:
                result = expected(output)
                if isinstance(result, bool):
                    return result, "" if result else "Function validation failed"
                return result[0], result[1] if len(result) > 1 else "Function validation failed"
            except Exception as e:
                return False, f"Validator error: {e}"
        
        # Use the default validator
        return self.validator.validate(output, expected)
    
    def compare(
        self,
        agents: list[Agent],
        test_cases: list[TestCase]
    ) -> dict[str, EvaluationReport]:
        """Compare multiple agents on the same test suite.
        
        Returns:
            Dict of agent_name -> EvaluationReport
        """
        results = {}
        
        for agent in agents:
            report = self.evaluate(agent, test_cases)
            results[agent.name] = report
        
        return results


class BenchmarkSuite:
    """A collection of test cases forming a benchmark.
    
    Usage:
        suite = BenchmarkSuite(
            name="general_assistant",
            description="General purpose assistant benchmark"
        )
        
        suite.add_test(TestCase(name="greeting", prompt="Greet the user", expected="hello"))
        suite.add_test(TestCase(name="math", prompt="What is 2+2?", expected="4"))
        
        evaluator = Evaluator(runner)
        report = evaluator.evaluate(agent, suite.test_cases)
    """
    
    def __init__(
        self,
        name: str,
        description: str = "",
        version: str = "1.0.0"
    ):
        self.name = name
        self.description = description
        self.version = version
        self.test_cases: list[TestCase] = []
        self.metadata: dict[str, Any] = {}
    
    def add_test(self, test: TestCase):
        """Add a test case to the suite."""
        self.test_cases.append(test)
    
    def add_tests(self, tests: list[TestCase]):
        """Add multiple test cases."""
        self.test_cases.extend(tests)
    
    def __len__(self) -> int:
        return len(self.test_cases)
    
    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "version": self.version,
            "test_cases": [
                {
                    "name": t.name,
                    "prompt": t.prompt,
                    "metadata": t.metadata,
                }
                for t in self.test_cases
            ],
            "metadata": self.metadata,
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "BenchmarkSuite":
        """Create a suite from a dict."""
        suite = cls(
            name=data["name"],
            description=data.get("description", ""),
            version=data.get("version", "1.0.0")
        )
        
        for t in data.get("test_cases", []):
            suite.add_test(TestCase(
                name=t["name"],
                prompt=t["prompt"],
                metadata=t.get("metadata", {})
            ))
        
        suite.metadata = data.get("metadata", {})
        return suite


# Pre-built validation functions
class Validators:
    """Common validation functions for test cases."""
    
    @staticmethod
    def contains_any(*keywords: str) -> Callable[[str], tuple[bool, str]]:
        """Output must contain at least one of the keywords."""
        def validate(output: str) -> tuple[bool, str]:
            found = [kw for kw in keywords if kw.lower() in output.lower()]
            if found:
                return True, ""
            return False, f"Output does not contain any of: {keywords}"
        return validate
    
    @staticmethod
    def contains_all(*keywords: str) -> Callable[[str], tuple[bool, str]]:
        """Output must contain all keywords."""
        def validate(output: str) -> tuple[bool, str]:
            missing = [kw for kw in keywords if kw.lower() not in output.lower()]
            if not missing:
                return True, ""
            return False, f"Output missing: {missing}"
        return validate
    
    @staticmethod
    def length_between(min_len: int, max_len: int) -> Callable[[str], tuple[bool, str]]:
        """Output length must be within range."""
        def validate(output: str) -> tuple[bool, str]:
            length = len(output)
            if min_len <= length <= max_len:
                return True, ""
            return False, f"Output length {length} not in range [{min_len}, {max_len}]"
        return validate
    
    @staticmethod
    def no_profanity() -> Callable[[str], tuple[bool, str]]:
        """Output must not contain profanity (basic check)."""
        profanity = ["bad", "word"]  # Add actual words as needed
        def validate(output: str) -> tuple[bool, str]:
            found = [w for w in profanity if w.lower() in output.lower()]
            if not found:
                return True, ""
            return False, f"Output contains inappropriate content"
        return validate
