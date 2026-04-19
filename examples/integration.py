"""Example demonstrating Agents as Tools, Human-in-the-Loop, and MCP."""

from openai_agents_python import (
    Agent,
    AgentRunner,
    AgentAsToolConfig,
    AgentToolCollection,
    ToolCollection,
    ConsoleHumanProvider,
    CallbackHumanProvider,
    ApprovalPolicy,
    AgentWithHumanLoop,
    MCPServerConfig,
    MCPClient,
    MCPToolCollection,
)


def agents_as_tools_example():
    """Demonstrate using agents as tools within another agent."""
    print("=== Agents as Tools Example ===\n")
    
    # Create specialized agents
    researcher = Agent(
        name="researcher",
        instructions="You research topics and provide factual information with sources."
    )
    
    critic = Agent(
        name="critic",
        instructions="You evaluate arguments and provide constructive criticism."
    )
    
    writer = Agent(
        name="writer",
        instructions="You write clear, engaging content."
    )
    
    # Create runner
    try:
        runner = AgentRunner()
    except ImportError:
        print("Error: openai package not installed. Install: pip install openai")
        return
    
    # Configure agents as tools
    research_tool_config = AgentAsToolConfig(
        agent=researcher,
        description="Use this to research facts and find information"
    )
    
    critic_tool_config = AgentAsToolConfig(
        agent=critic,
        description="Use this to get critical evaluation of an argument"
    )
    
    # Create agent tool collection
    agent_tools = AgentToolCollection()
    agent_tools.add_config(research_tool_config, runner)
    agent_tools.add_config(critic_tool_config, runner)
    
    print(f"Agents as tools: {agent_tools.list_names()}")
    print()
    
    # Convert to standard tool collection for use with an agent
    writer_tools = agent_tools.to_tool_collection()
    print(f"Converted to ToolCollection: {len(writer_tools)} tools")
    print()
    
    # Add to writer agent
    writer.tools = writer_tools
    
    print("Writer agent now has researcher and critic as callable tools!")
    print()


def human_in_the_loop_example():
    """Demonstrate human-in-the-loop approval."""
    print("=== Human-in-the-Loop Example ===\n")
    
    # Create approval policy
    policy = ApprovalPolicy()
    
    # Final output always needs approval
    policy.always_require = []  # We'll demo with custom rules
    
    # Add custom rule: long outputs need approval
    def long_output_rule(request):
        output = request.context.get("output", "")
        if len(output) > 500:
            return True
        return None  # Defer to other rules
    
    policy.add_rule(long_output_rule)
    
    print("Approval policy configured:")
    print(f"  Always approve: {[a.value for a in policy.always_approve]}")
    print(f"  Always require: {[a.value for a in policy.always_require]}")
    print(f"  Custom rules: {len(policy.custom_rules)}")
    print()
    
    # Create console human provider
    console_provider = ConsoleHumanProvider(timeout_seconds=60)
    
    # Create callback provider (for integration with UIs/webhooks)
    def approval_callback(request):
        print(f"[UI Integration] Approval needed: {request.description}")
        return ApprovalResult(status="approved")
    
    callback_provider = CallbackHumanProvider(callback=approval_callback)
    
    print("Human providers:")
    print(f"  Console provider available: {console_provider.is_available()}")
    print(f"  Callback provider available: {callback_provider.is_available()}")
    print()
    
    print("Note: In production, connect ConsoleHumanProvider to your CLI")
    print("or use CallbackHumanProvider for web UI integration.")
    print()


def mcp_example():
    """Demonstrate MCP client connection."""
    print("=== MCP Client Example ===\n")
    
    # Example MCP server configurations
    filesystem_config = MCPServerConfig(
        name="filesystem",
        command="npx",
        args=["mcp-server-filesystem", "/allowed/path"]
    )
    
    github_config = MCPServerConfig(
        name="github",
        command="npx",
        args=["mcp-server-github", "--token", "your-token"]
    )
    
    print(f"MCP Server: {filesystem_config.name}")
    print(f"  Command: {filesystem_config.command}")
    print(f"  Args: {filesystem_config.args}")
    print()
    
    # Create client (doesn't start server yet)
    client = MCPClient(filesystem_config)
    
    print(f"Client created: {client}")
    print(f"  Is running: {client.is_running}")
    print()
    
    # Create multi-server config
    multi_config = MCPMultiServerConfig(servers=[filesystem_config, github_config])
    multi_client = MCPMultiClient(multi_config)
    
    print(f"Multi-client: {multi_client}")
    print()
    
    print("Note: MCP servers must be installed separately.")
    print("Example: npx @modelcontextprotocol/server-filesystem /path")
    print()


def main():
    print("=" * 60)
    print("OpenAI Agents Python - Advanced Features Demo")
    print("=" * 60)
    print()
    
    agents_as_tools_example()
    human_in_the_loop_example()
    mcp_example()
    
    print("=" * 60)
    print("Demo Complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()
