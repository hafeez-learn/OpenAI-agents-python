"""OpenAI API integration for running agents."""

import os
from dataclasses import dataclass, field
from typing import Any

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

from openai_agents_python.agent import Agent
from openai_agents_python.memory import ConversationMemory
from openai_agents_python.tools import ToolCollection


@dataclass
class RunResult:
    """Result from running an agent."""
    
    output: str
    agent_name: str
    success: bool
    error: str | None = None
    usage: dict[str, int] | None = None


class AgentRunner:
    """Runs agents using the OpenAI API."""
    
    def __init__(self, api_key: str | None = None):
        if OpenAI is None:
            raise ImportError("openai package required. Install: pip install openai")
        self.client = OpenAI(api_key=api_key or os.environ.get("OPENAI_API_KEY"))
    
    def run(
        self,
        agent: Agent,
        prompt: str,
        memory: ConversationMemory | None = None,
        stream: bool = False,
    ) -> RunResult:
        """Run an agent with a prompt.
        
        Args:
            agent: The agent to run
            prompt: User input
            memory: Optional conversation memory
            stream: Enable streaming responses
        
        Returns:
            RunResult with the agent's response
        """
        if memory is None:
            memory = ConversationMemory()
        
        # Build messages
        messages = [{"role": "system", "content": agent.instructions}]
        messages.extend(memory.get_openai_format())
        messages.append({"role": "user", "content": prompt})
        
        # Build tools if agent has them
        tools = None
        if hasattr(agent, 'tools') and agent.tools:
            tool_collection = agent.tools
            if isinstance(tool_collection, ToolCollection):
                tools = self._convert_tools(tool_collection)
        
        try:
            response = self.client.chat.completions.create(
                model=agent.model,
                messages=messages,
                temperature=agent.temperature,
                tools=tools,
                stream=stream,
            )
            
            if stream:
                # Collect streaming response
                output = ""
                for chunk in response:
                    if chunk.choices[0].delta.content:
                        output += chunk.choices[0].delta.content
                return RunResult(output=output, agent_name=agent.name, success=True)
            else:
                output = response.choices[0].message.content or ""
                return RunResult(
                    output=output,
                    agent_name=agent.name,
                    success=True,
                    usage={
                        "prompt_tokens": response.usage.prompt_tokens if response.usage else 0,
                        "completion_tokens": response.usage.completion_tokens if response.usage else 0,
                    }
                )
        except Exception as e:
            return RunResult(
                output="",
                agent_name=agent.name,
                success=False,
                error=str(e)
            )
    
    def _convert_tools(self, tool_collection: ToolCollection) -> list[dict]:
        """Convert ToolCollection to OpenAI function format."""
        tools = []
        for tool in tool_collection.list_tools():
            tools.append({
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.parameters or {
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                }
            })
        return tools


class ParallelRunner:
    """Run multiple agents in parallel and collect results."""
    
    def __init__(self, runner: AgentRunner | None = None):
        self.runner = runner or AgentRunner()
    
    def run_agents(
        self,
        agents: list[Agent],
        prompt: str,
        memory: ConversationMemory | None = None,
    ) -> list[RunResult]:
        """Run multiple agents in parallel with the same prompt.
        
        Useful for getting multiple perspectives on the same question.
        
        Returns:
            List of results from each agent
        """
        import concurrent.futures
        
        results = []
        with concurrent.futures.ThreadPoolExecutor() as executor:
            futures = {
                executor.submit(self.runner.run, agent, prompt, memory): agent
                for agent in agents
            }
            for future in concurrent.futures.as_completed(futures):
                results.append(future.result())
        
        return results
