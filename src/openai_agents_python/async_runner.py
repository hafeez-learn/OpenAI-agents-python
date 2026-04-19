"""Async runner and webhook support for non-blocking agent execution."""

import asyncio
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable
from enum import Enum


class AsyncRunnerStatus(Enum):
    """Status of an async agent run."""
    
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class AsyncRun:
    """Represents an asynchronous agent run.
    
    Attributes:
        id: Unique run identifier
        agent_name: Name of the agent
        prompt: Input prompt
        status: Current status
        created_at: When the run was created
        started_at: When execution started
        completed_at: When execution completed
        output: Result output (when completed)
        error: Error message (when failed)
    """
    
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    agent_name: str = ""
    prompt: str = ""
    status: AsyncRunnerStatus = AsyncRunnerStatus.PENDING
    created_at: datetime = field(default_factory=datetime.now)
    started_at: datetime | None = None
    completed_at: datetime | None = None
    output: str | None = None
    error: str | None = None
    
    @property
    def is_complete(self) -> bool:
        return self.status in (AsyncRunnerStatus.COMPLETED, AsyncRunnerStatus.FAILED, AsyncRunnerStatus.CANCELLED)
    
    @property
    def duration_ms(self) -> float | None:
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds() * 1000
        return None
    
    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "agent_name": self.agent_name,
            "prompt": self.prompt,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "output": self.output,
            "error": self.error,
            "duration_ms": self.duration_ms,
        }


class WebhookEvent(Enum):
    """Types of webhook events."""
    
    RUN_STARTED = "run_started"
    RUN_COMPLETED = "run_completed"
    RUN_FAILED = "run_failed"
    RUN_PROGRESS = "run_progress"


@dataclass
class WebhookPayload:
    """Payload sent to a webhook URL.
    
    Attributes:
        event: Type of event
        run_id: Associated run ID
        timestamp: When the event occurred
        data: Event-specific data
    """
    
    event: WebhookEvent
    run_id: str
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    data: dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> dict:
        return {
            "event": self.event.value,
            "run_id": self.run_id,
            "timestamp": self.timestamp,
            **self.data
        }


class WebhookSender(ABC):
    """Abstract base for sending webhook notifications."""
    
    @abstractmethod
    async def send(self, payload: WebhookPayload) -> bool:
        """Send a webhook payload. Returns True on success."""
        ...


class HTTPWebhookSender(WebhookSender):
    """Send webhooks via HTTP POST.
    
    Usage:
        sender = HTTPWebhookSender("https://example.com/webhook")
        payload = WebhookPayload(WebhookEvent.RUN_COMPLETED, run_id="123", data={"output": "result"})
        await sender.send(payload)
    """
    
    def __init__(self, url: str, headers: dict[str, str] | None = None, timeout: float = 30.0):
        self.url = url
        self.headers = headers or {"Content-Type": "application/json"}
        self.timeout = timeout
    
    async def send(self, payload: WebhookPayload) -> bool:
        """Send webhook via HTTP POST."""
        try:
            import aiohttp
            
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.url,
                    json=payload.to_dict(),
                    headers=self.headers,
                    timeout=aiohttp.ClientTimeout(total=self.timeout)
                ) as response:
                    return response.status in (200, 201, 202)
        except Exception as e:
            print(f"Webhook send error: {e}")
            return False


class CallbackWebhookSender(WebhookSender):
    """Webhook sender that calls a local callback function."""
    
    def __init__(self, callback: Callable[[WebhookPayload], Any]):
        self.callback = callback
    
    async def send(self, payload: WebhookPayload) -> bool:
        """Invoke the callback."""
        try:
            result = self.callback(payload)
            if asyncio.iscoroutine(result):
                await result
            return True
        except Exception as e:
            print(f"Callback error: {e}")
            return False


class AsyncAgentRunner:
    """Async wrapper for running agents without blocking.
    
    Usage:
        runner = AsyncAgentRunner(agent_runner)
        
        # Non-blocking call
        run = await runner.run_async(agent, "Long running task...")
        
        # Check status later
        run = await runner.get_run(run.id)
        if run.is_complete:
            print(run.output)
        
        # Or await completion
        run = await runner.wait_for_completion(run.id, timeout=60.0)
    """
    
    def __init__(self, sync_runner: Any | None = None):
        self._sync_runner = sync_runner or Any
        self._runs: dict[str, AsyncRun] = {}
        self._webhooks: list[WebhookSender] = []
    
    def add_webhook(self, webhook: WebhookSender):
        """Add a webhook to notify on events."""
        self._webhooks.append(webhook)
    
    async def _notify_webhooks(self, event: WebhookEvent, run: AsyncRun, data: dict = None):
        """Send webhook notifications."""
        if not self._webhooks:
            return
        
        payload = WebhookPayload(
            event=event,
            run_id=run.id,
            data=data or {}
        )
        
        for webhook in self._webhooks:
            try:
                await webhook.send(payload)
            except Exception as e:
                print(f"Webhook notification error: {e}")
    
    async def run_async(
        self,
        agent: Any,
        prompt: str,
        run_id: str | None = None
    ) -> AsyncRun:
        """Start an async agent run.
        
        Returns immediately with a run object that can be checked later.
        """
        run = AsyncRun(
            id=run_id or str(uuid.uuid4()),
            agent_name=agent.name,
            prompt=prompt,
            status=AsyncRunnerStatus.PENDING
        )
        
        self._runs[run.id] = run
        
        # Notify started
        await self._notify_webhooks(WebhookEvent.RUN_STARTED, run)
        
        # Schedule the actual execution
        asyncio.create_task(self._execute_run(run, agent, prompt))
        
        return run
    
    async def _execute_run(self, run: AsyncRun, agent: Any, prompt: str):
        """Execute the agent run in the background."""
        run.status = AsyncRunnerStatus.RUNNING
        run.started_at = datetime.now()
        
        try:
            # Run sync code in thread pool
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,
                lambda: self._sync_runner.run(agent, prompt)
            )
            
            run.output = result.output
            run.status = AsyncRunnerStatus.COMPLETED
            run.completed_at = datetime.now()
            
            await self._notify_webhooks(
                WebhookEvent.RUN_COMPLETED,
                run,
                {"output": result.output, "success": result.success}
            )
        
        except Exception as e:
            run.error = str(e)
            run.status = AsyncRunnerStatus.FAILED
            run.completed_at = datetime.now()
            
            await self._notify_webhooks(
                WebhookEvent.RUN_FAILED,
                run,
                {"error": str(e)}
            )
    
    async def get_run(self, run_id: str) -> AsyncRun | None:
        """Get the current state of a run."""
        return self._runs.get(run_id)
    
    async def wait_for_completion(
        self,
        run_id: str,
        timeout: float = 60.0
    ) -> AsyncRun | None:
        """Wait for a run to complete.
        
        Args:
            run_id: ID of the run to wait for
            timeout: Maximum seconds to wait
            
        Returns:
            The completed AsyncRun or None if not found/timeout
        """
        run = self._runs.get(run_id)
        if not run:
            return None
        
        if run.is_complete:
            return run
        
        deadline = asyncio.get_event_loop().time() + timeout
        
        while asyncio.get_event_loop().time() < deadline:
            run = self._runs.get(run_id)
            if run and run.is_complete:
                return run
            await asyncio.sleep(0.5)
        
        return run  # Return even if not complete (timeout)
    
    async def cancel_run(self, run_id: str) -> bool:
        """Cancel a pending/running run."""
        run = self._runs.get(run_id)
        if not run:
            return False
        
        if run.is_complete:
            return False
        
        run.status = AsyncRunnerStatus.CANCELLED
        run.completed_at = datetime.now()
        return True
    
    def list_runs(
        self,
        status: AsyncRunnerStatus | None = None,
        limit: int = 100
    ) -> list[AsyncRun]:
        """List runs, optionally filtered by status."""
        runs = list(self._runs.values())
        
        if status:
            runs = [r for r in runs if r.status == status]
        
        # Sort by created_at descending
        runs.sort(key=lambda r: r.created_at, reverse=True)
        
        return runs[:limit]
    
    def get_stats(self) -> dict:
        """Get statistics about runs."""
        runs = list(self._runs.values())
        
        return {
            "total": len(runs),
            "pending": sum(1 for r in runs if r.status == AsyncRunnerStatus.PENDING),
            "running": sum(1 for r in runs if r.status == AsyncRunnerStatus.RUNNING),
            "completed": sum(1 for r in runs if r.status == AsyncRunnerStatus.COMPLETED),
            "failed": sum(1 for r in runs if r.status == AsyncRunnerStatus.FAILED),
            "cancelled": sum(1 for r in runs if r.status == AsyncRunnerStatus.CANCELLED),
        }


class AsyncBatchRunner:
    """Run multiple agent tasks asynchronously.
    
    Similar to BatchRunner but fully async.
    
    Usage:
        async_runner = AsyncBatchRunner()
        
        results = await async_runner.run(
            agent,
            ["prompt1", "prompt2", "prompt3"],
            max_concurrent=5
        )
        
        for result in results:
            print(result.output)
    """
    
    def __init__(self, sync_runner: Any | None = None):
        self._sync_runner = sync_runner or Any
    
    async def run(
        self,
        agent: Any,
        prompts: list[str],
        max_concurrent: int = 10
    ) -> list[Any]:
        """Run agent on multiple prompts concurrently.
        
        Args:
            agent: Agent to run
            prompts: List of prompts
            max_concurrent: Maximum concurrent executions
            
        Returns:
            List of RunResult objects
        """
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def run_one(prompt: str) -> Any:
            async with semaphore:
                loop = asyncio.get_event_loop()
                return await loop.run_in_executor(
                    None,
                    lambda: self._sync_runner.run(agent, prompt)
                )
        
        tasks = [run_one(p) for p in prompts]
        return await asyncio.gather(*tasks, return_exceptions=True)
