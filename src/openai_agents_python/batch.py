"""Batch runner for processing multiple prompts with an agent."""

import concurrent.futures
import asyncio
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Iterator
from concurrent.futures import ThreadPoolExecutor

from openai_agents_python.agent import Agent
from openai_agents_python.openai_runner import AgentRunner, RunResult


@dataclass
class BatchResult:
    """Result of a batch run.
    
    Attributes:
        total: Total number of prompts
        successful: Number of successful runs
        failed: Number of failed runs
        results: Individual run results
        started_at: When the batch started
        completed_at: When the batch completed
    """
    
    total: int
    results: list[RunResult] = field(default_factory=list)
    started_at: datetime = field(default_factory=datetime.now)
    completed_at: datetime | None = None
    errors: list[dict] = field(default_factory=list)
    
    @property
    def successful(self) -> int:
        return sum(1 for r in self.results if r.success)
    
    @property
    def failed(self) -> int:
        return self.total - self.successful
    
    @property
    def success_rate(self) -> float:
        if self.total == 0:
            return 0.0
        return self.successful / self.total
    
    def duration_seconds(self) -> float | None:
        if self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None
    
    def get_outputs(self) -> list[str]:
        """Get list of outputs from successful runs."""
        return [r.output for r in self.results if r.success]
    
    def get_errors(self) -> list[str]:
        """Get list of errors from failed runs."""
        return [r.error for r in self.results if not r.success]
    
    def summary(self) -> dict:
        """Get a summary dict of the batch run."""
        return {
            "total": self.total,
            "successful": self.successful,
            "failed": self.failed,
            "success_rate": self.success_rate,
            "duration_seconds": self.duration_seconds(),
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }


@dataclass
class BatchConfig:
    """Configuration for batch processing.
    
    Attributes:
        max_workers: Maximum concurrent workers (default 3)
        retry_failed: Whether to retry failed runs
        max_retries: Maximum retries per prompt
        delay_between: Delay between batches (seconds)
        stop_on_error: Stop entire batch on first error
    """
    
    max_workers: int = 3
    retry_failed: bool = False
    max_retries: int = 2
    delay_between: float = 0.0
    stop_on_error: bool = False


class BatchRunner:
    """Run an agent on multiple prompts efficiently.
    
    Supports both thread-based parallelism for sync runners
    and async execution for async runners.
    
    Usage:
        runner = AgentRunner()
        agent = Agent(name="processor", instructions="Process this: {input}")
        
        batch = BatchRunner(runner)
        result = batch.run_sync(agent, ["item1", "item2", "item3"])
        
        print(f"Success rate: {result.success_rate}")
        for output in result.get_outputs():
            print(output)
    """
    
    def __init__(self, agent_runner: AgentRunner | None = None, config: BatchConfig | None = None):
        self.runner = agent_runner or AgentRunner()
        self.config = config or BatchConfig()
    
    def run_sync(
        self,
        agent: Agent,
        prompts: list[str],
        format_fn: Callable[[str, RunResult], str] | None = None
    ) -> BatchResult:
        """Run agent on multiple prompts synchronously.
        
        Args:
            agent: Agent to run
            prompts: List of prompts to process
            format_fn: Optional function(output, result) to format each result
            
        Returns:
            BatchResult with all outputs and statistics
        """
        result = BatchResult(total=len(prompts))
        
        with ThreadPoolExecutor(max_workers=self.config.max_workers) as executor:
            future_to_prompt = {
                executor.submit(self._run_single, agent, prompt, format_fn): (i, prompt)
                for i, prompt in enumerate(prompts)
            }
            
            for future in concurrent.futures.as_completed(future_to_prompt):
                idx, prompt = future_to_prompt[future]
                try:
                    run_result = future.result()
                    result.results.append(run_result)
                except Exception as e:
                    result.errors.append({"index": idx, "prompt": prompt, "error": str(e)})
                    
                    if self.config.stop_on_error:
                        result.completed_at = datetime.now()
                        return result
        
        result.completed_at = datetime.now()
        return result
    
    def _run_single(
        self,
        agent: Agent,
        prompt: str,
        format_fn: Callable[[str, RunResult], str] | None = None
    ) -> RunResult:
        """Run agent on a single prompt with optional retries."""
        last_result = None
        
        for attempt in range(self.config.max_retries if self.config.retry_failed else 1):
            result = self.runner.run(agent, prompt)
            last_result = result
            
            if result.success:
                if format_fn:
                    result.output = format_fn(result.output, result)
                return result
            
            if attempt < self.config.max_retries - 1:
                import time
                time.sleep(0.5 * (attempt + 1))  # Simple backoff
        
        return last_result or RunResult(
            output="",
            agent_name=agent.name,
            success=False,
            error="Max retries exceeded"
        )
    
    async def run_async(
        self,
        agent: Agent,
        prompts: list[str],
        format_fn: Callable[[str, RunResult], str] | None = None
    ) -> BatchResult:
        """Run agent on multiple prompts asynchronously.
        
        Args:
            agent: Agent to run
            prompts: List of prompts to process
            format_fn: Optional function to format each result
            
        Returns:
            BatchResult with all outputs and statistics
        """
        result = BatchResult(total=len(prompts))
        
        semaphore = asyncio.Semaphore(self.config.max_workers)
        
        async def run_with_semaphore(idx: int, prompt: str):
            async with semaphore:
                return idx, await asyncio.to_thread(self._run_single, agent, prompt, format_fn)
        
        tasks = [
            run_with_semaphore(i, prompt)
            for i, prompt in enumerate(prompts)
        ]
        
        for completed in asyncio.as_completed(tasks):
            idx, run_result = await completed
            result.results.append(run_result)
            
            if self.config.stop_on_error and not run_result.success:
                result.completed_at = datetime.now()
                return result
        
        result.completed_at = datetime.now()
        return result
    
    def run_streaming(
        self,
        agent: Agent,
        prompts: list[str]
    ) -> Iterator[tuple[int, str, RunResult | None]]:
        """Run agent on multiple prompts, yielding results as they complete.
        
        Yields:
            Tuple of (index, output, result) for each completed prompt
        """
        with ThreadPoolExecutor(max_workers=self.config.max_workers) as executor:
            future_to_idx = {
                executor.submit(self._run_single, agent, prompt): i
                for i, prompt in enumerate(prompts)
            }
            
            for future in concurrent.futures.as_completed(future_to_idx):
                idx = future_to_idx[future]
                try:
                    result = future.result()
                    yield idx, result.output, result
                except Exception as e:
                    yield idx, "", RunResult(
                        output="",
                        agent_name=agent.name,
                        success=False,
                        error=str(e)
                    )


class BatchRunnerPool:
    """Pool of BatchRunners for different agents.
    
    Manages multiple batch runners for different agents,
    useful when you have many different agent types to run.
    """
    
    def __init__(self):
        self._runners: dict[str, BatchRunner] = {}
    
    def get(self, agent_name: str, runner: AgentRunner | None = None) -> BatchRunner:
        """Get or create a BatchRunner for an agent."""
        if agent_name not in self._runners:
            self._runners[agent_name] = BatchRunner(runner)
        return self._runners[agent_name]
    
    def run(
        self,
        agent: Agent,
        prompts: list[str],
        **kwargs
    ) -> BatchResult:
        """Run using the appropriate BatchRunner."""
        batch_runner = self.get(agent.name, kwargs.get('runner'))
        return batch_runner.run_sync(agent, prompts, kwargs.get('format_fn'))
    
    def __len__(self) -> int:
        return len(self._runners)
