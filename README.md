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
- 🔄 **Agents as Tools** — Use agents as callable tools within other agents
- 👤 **Human-in-the-Loop** — Pause for human approval before actions
- 🔌 **MCP Client** — Connect to Model Context Protocol servers
- 📁 **File Tools** — Built-in read/write/search file operations
- 📦 **Batch Processing** — Run agents on multiple prompts efficiently
- 💾 **Persistence** — Save/load agent configs and memory to disk
- 🧪 **Evaluation** — Test agents against benchmark suites
- 🌐 **Async & Webhooks** — Non-blocking execution with webhook notifications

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

## Examples

See the `examples/` directory:

| File | Description |
|------|-------------|
| `basic.py` | Simple agent setup |
| `advanced.py` | Handoffs, tools, guardrails, memory |
| `streaming.py` | Real-time streaming responses |
| `workflows.py` | Sequential workflows and error handling |
| `observability.py` | Structured outputs, tracing, templates |
| `integration.py` | Agents as tools, human-in-the-loop, MCP |
| `utilities.py` | File tools, batch, async, persistence, evaluation |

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
├── openai_runner.py     # OpenAI API integration
├── workflows.py         # Sequential/conditional workflows
├── errors.py            # Retry logic and validation
├── outputs.py           # Structured output parsing
├── tracing.py           # Tracing and observability
├── prompts.py           # Prompt templates
├── pool.py              # Agent pooling for load balancing
├── agent_as_tool.py     # Agents as callable tools
├── human_in_the_loop.py # Human approval workflows
├── mcp_client.py        # MCP server integration
├── file_tools.py        # File operations tools
├── batch.py             # Batch processing
├── persistence.py       # Save/load agents
├── evaluation.py        # Testing & benchmarks
└── async_runner.py      # Async execution + webhooks
```

## License

MIT
