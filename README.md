# OpenAI Agents Python

A lightweight, powerful framework for multi-agent workflows inspired by the OpenAI Agents SDK.

## Features

- 🤖 **Agent Abstraction** — Clean interface for defining AI agents with specific roles
- 🔄 **Multi-Agent Orchestration** — Coordinate multiple agents to work together
- 🔀 **Agent Handoffs** — Agents can transfer conversations to other agents
- 🔗 **Tools** — Extend agents with custom tools (web search, calculators, APIs)
- 🛡️ **Guardrails** — Validate input and output for safety/quality control
- 💾 **Memory** — Built-in conversation history management
- 📺 **Streaming** — Real-time streaming responses
- 💬 **Chat Interface** — Simple messaging between agents
- 🔁 **Sequential Workflows** — Chain agents in a pipeline
- ⚡ **Parallel Execution** — Run multiple agents simultaneously
- 🛡️ **Error Handling** — Automatic retries with exponential backoff
- ✅ **Result Validation** — Validate outputs against rules
- 📊 **Structured Outputs** — Parse agent responses into JSON/markdown
- 🔍 **Tracing** — Full observability into agent runs
- 📝 **Prompt Templates** — Reusable prompt patterns
- 🔀 **Agent Pooling** — Load balancing across agent instances

## Installation

```bash
pip install openai-agents-python
```

Or from source:

```bash
git clone https://github.com/hafeez-learn/OpenAI-agents-python.git
cd OpenAI-agents-python
pip install -e .
```

For OpenAI API integration:

```bash
pip install openai-agents-python[openai]
```

## Quick Start

```python
from openai_agents_python import Agent, MultiAgentSystem

# Create agents with specific roles
researcher = Agent(
    name="researcher",
    instructions="You research topics thoroughly and cite sources."
)

writer = Agent(
    name="writer", 
    instructions="You write clear, engaging content based on research."
)

# Create a multi-agent system
system = MultiAgentSystem(agents=[researcher, writer])

# Run a task
result = system.run("Explain quantum computing")
```

## OpenAI Integration

```python
from openai_agents_python import Agent, AgentRunner

agent = Agent(
    name="assistant",
    instructions="You are a helpful assistant."
)

runner = AgentRunner()
result = runner.run(agent, "What is Python?")

print(result.output)
print(f"Success: {result.success}")
```

## Sequential Workflows

```python
from openai_agents_python import (
    Agent, AgentRunner, SequentialWorkflow, WorkflowStep
)

# Create agents
researcher = Agent(name="researcher", instructions="Research the topic.")
writer = Agent(name="writer", instructions="Write a summary.")

# Build pipeline
workflow = SequentialWorkflow(name="research_pipeline")
workflow.add_step(WorkflowStep(name="research", agent=researcher))
workflow.add_step(WorkflowStep(name="write", agent=writer))

# Execute
runner = AgentRunner()
result = workflow.execute("quantum computing", runner)
print(result.final_output)
```

## Error Handling & Retries

```python
from openai_agents_python import (
    Agent, AgentRunner, RetryConfig, ResultValidator, 
    ValidationRules, AgentWithRetry
)

runner = AgentRunner()
retry_config = RetryConfig(max_attempts=3, initial_delay=1.0)
validator = ResultValidator([
    ValidationRules.min_length(100),
    ValidationRules.max_length(1000),
])

safe_runner = AgentWithRetry(runner, retry_config, validator)
result = safe_runner.run(agent, prompt)
```

## Structured Outputs

```python
from openai_agents_python import JsonParser, MarkdownParser

# Parse JSON from agent output
parser = JsonParser()
result = parser.parse(agent_output)
if result.success:
    data = result.data

# Parse markdown sections
md_parser = MarkdownParser()
result = md_parser.parse(agent_output)
sections = result.data  # dict of section_name -> content
```

## Tracing & Observability

```python
from openai_agents_python import get_collector, Trace, RunStatus

collector = get_collector()

trace = Trace(id="run-001", agent_name="researcher", prompt="...")
trace.add_span("api_call").finish()
trace.status = RunStatus.COMPLETED

collector.add(trace)
print(collector.summary())
```

## Prompt Templates

```python
from openai_agents_python import AgentTemplates, TemplateRegistry

# Use built-in templates
researcher_tpl = AgentTemplates.researcher()
rendered = researcher_tpl.render(topic="AI")

# Create custom template
from openai_agents_python import PromptTemplate
custom = PromptTemplate(
    name="my_template",
    template="You are a {role}. Help with {task}.",
    variables=["role", "task"]
)

# Registry
registry = TemplateRegistry()
registry.register(custom)
```

## Examples

See the `examples/` directory:

| File | Description |
|------|-------------|
| `basic.py` | Simple agent setup |
| `advanced.py` | Handoffs, tools, guardrails, memory |
| `streaming.py` | Real-time streaming responses |
| `workflows.py` | Sequential workflows and error handling |
| `observability.py` | Structured outputs, tracing, templates |

## Architecture

```
src/openai_agents_python/
├── __init__.py          # Main package exports
├── agent.py             # Agent class definition
├── multi_agent.py       # Multi-agent orchestration
├── handoffs.py          # Agent-to-agent transfer
├── tools.py             # Tool system
├── guardrails.py        # Input/output validation
├── memory.py            # Conversation history
├── streaming.py         # Streaming responses
├── openai_runner.py    # OpenAI API integration
├── workflows.py         # Sequential/conditional workflows
├── errors.py            # Retry logic and validation
├── outputs.py           # Structured output parsing
├── tracing.py           # Tracing and observability
├── prompts.py           # Prompt templates
└── pool.py              # Agent pooling for load balancing
```

## License

MIT
