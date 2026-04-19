# OpenAI Agents Python

A lightweight, powerful framework for multi-agent workflows inspired by the OpenAI Agents SDK.

## Overview

This framework provides a clean, Pythonic way to build applications powered by multiple AI agents that work together to solve complex tasks.

## Features

- 🤖 **Agent Abstraction** — Clean interface for defining AI agents with specific roles
- 🔄 **Multi-Agent Orchestration** — Coordinate multiple agents to work together
- 💬 **Chat Interface** — Simple messaging between agents
- 🔗 **Tool Integration** — Extend agents with custom tools and capabilities
- 📝 **Structured Output** — Parse agent responses into typed schemas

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

## Architecture

```
agents/          # Agent definitions
core/            # Core framework utilities
src/             # Main package
```

## License

MIT
