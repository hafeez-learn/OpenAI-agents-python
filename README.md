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

See the `examples/` directory for more:

- `basic.py` — Simple agent setup
- `advanced.py` — Handoffs, tools, guardrails, and memory
- `streaming.py` — Real-time streaming responses

## Architecture

```
src/openai_agents_python/
├── __init__.py       # Main package exports
├── agent.py          # Agent class definition
├── multi_agent.py    # Multi-agent orchestration
├── handoffs.py       # Agent-to-agent transfer
├── tools.py          # Tool system
├── guardrails.py     # Input/output validation
├── memory.py         # Conversation history
└── streaming.py      # Streaming responses
```

## License

MIT
