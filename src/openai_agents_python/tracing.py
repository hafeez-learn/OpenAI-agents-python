"""Tracing and observability for agent runs."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from enum import Enum
import json


class RunStatus(Enum):
    STARTED = "started"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRY = "retry"


@dataclass
class Span:
    """A single span in a trace (represents one operation)."""
    
    name: str
    start_time: datetime = field(default_factory=datetime.now)
    end_time: datetime | None = None
    status: RunStatus = RunStatus.STARTED
    metadata: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    
    def duration_ms(self) -> float | None:
        """Calculate duration in milliseconds."""
        if self.end_time:
            return (self.end_time - self.start_time).total_seconds() * 1000
        return None
    
    def finish(self, status: RunStatus = RunStatus.COMPLETED, error: str | None = None):
        """Mark span as finished."""
        self.end_time = datetime.now()
        self.status = status
        self.error = error


@dataclass 
class Trace:
    """A complete trace of an agent run."""
    
    id: str
    agent_name: str
    prompt: str
    started_at: datetime = field(default_factory=datetime.now)
    completed_at: datetime | None = None
    status: RunStatus = RunStatus.STARTED
    spans: list[Span] = field(default_factory=list)
    final_output: str | None = None
    error: str | None = None
    
    def add_span(self, name: str) -> Span:
        """Add and return a new span."""
        span = Span(name=name)
        self.spans.append(span)
        return span
    
    def total_duration_ms(self) -> float | None:
        """Calculate total trace duration."""
        if self.completed_at:
            return (self.completed_at - self.started_at).total_seconds() * 1000
        return None
    
    def to_dict(self) -> dict:
        """Serialize to dict."""
        return {
            "id": self.id,
            "agent_name": self.agent_name,
            "prompt": self.prompt,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "status": self.status.value,
            "duration_ms": self.total_duration_ms(),
            "spans": [
                {
                    "name": s.name,
                    "duration_ms": s.duration_ms(),
                    "status": s.status.value,
                    "error": s.error,
                    "metadata": s.metadata
                }
                for s in self.spans
            ],
            "final_output": self.final_output,
            "error": self.error
        }
    
    def to_json(self) -> str:
        """Serialize to JSON string."""
        return json.dumps(self.to_dict(), indent=2)


class TraceCollector:
    """Collects and stores traces for analysis."""
    
    def __init__(self, max_traces: int = 1000):
        self.traces: list[Trace] = []
        self.max_traces = max_traces
    
    def add(self, trace: Trace):
        """Add a trace."""
        self.traces.append(trace)
        if len(self.traces) > self.max_traces:
            self.traces = self.traces[-self.max_traces:]
    
    def get_recent(self, limit: int = 10) -> list[Trace]:
        """Get most recent traces."""
        return self.traces[-limit:]
    
    def get_by_agent(self, agent_name: str) -> list[Trace]:
        """Get all traces for a specific agent."""
        return [t for t in self.traces if t.agent_name == agent_name]
    
    def get_failed(self) -> list[Trace]:
        """Get all failed traces."""
        return [t for t in self.traces if t.status == RunStatus.FAILED]
    
    def summary(self) -> dict:
        """Get summary statistics."""
        total = len(self.traces)
        if total == 0:
            return {"total": 0}
        
        completed = len([t for t in self.traces if t.status == RunStatus.COMPLETED])
        failed = len([t for t in self.traces if t.status == RunStatus.FAILED])
        
        durations = [t.total_duration_ms() for t in self.traces if t.total_duration_ms()]
        avg_duration = sum(durations) / len(durations) if durations else 0
        
        return {
            "total": total,
            "completed": completed,
            "failed": failed,
            "success_rate": completed / total if total > 0 else 0,
            "avg_duration_ms": avg_duration
        }


# Global trace collector
_global_collector = TraceCollector()


def get_collector() -> TraceCollector:
    """Get the global trace collector."""
    return _global_collector
