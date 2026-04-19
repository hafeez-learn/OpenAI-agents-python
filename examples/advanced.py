"""Example demonstrating agent handoffs, tools, and memory."""

from openai_agents_python import (
    Agent,
    MultiAgentSystem,
    Handoff,
    HandoffConfig,
    Tool,
    ToolCollection,
    ConversationMemory,
    GuardrailConfig,
    InputGuardrail,
    GuardrailResult,
)


# Define tools
def get_weather(location: str) -> str:
    """Get weather for a location."""
    return f"Weather in {location}: Sunny, 25°C"


def search_web(query: str) -> str:
    """Search the web for information."""
    return f"Results for '{query}': Here's what I found..."


def calculator(expression: str) -> str:
    """Evaluate a math expression."""
    try:
        result = eval(expression)  # Note: in production, use safer evaluation
        return f"Result: {result}"
    except Exception as e:
        return f"Error: {e}"


# Create tools
weather_tool = Tool(
    name="get_weather",
    description="Get current weather for a city",
    function=get_weather,
    parameters={"location": {"type": "string", "description": "City name"}}
)

search_tool = Tool(
    name="search_web",
    description="Search the web",
    function=search_web,
    parameters={"query": {"type": "string", "description": "Search query"}}
)

calc_tool = Tool(
    name="calculator",
    description="Evaluate a math expression",
    function=calculator,
    parameters={"expression": {"type": "string", "description": "Math expression"}}
)

# Create agents with tools
research_agent = Agent(
    name="researcher",
    instructions="You research topics thoroughly. Use search_web to find information."
)
research_agent.tools = ToolCollection([search_tool, weather_tool])

writer_agent = Agent(
    name="writer",
    instructions="You write clear content based on research provided."
)

# Create agents with handoffs
triage_agent = Agent(
    name="triage",
    instructions="You route requests to the right agent."
)

# Handoff configuration
handoff_config = HandoffConfig(
    handoffs=[
        Handoff(
            name="researcher",
            description="For detailed research and fact-finding",
            agent=research_agent
        ),
        Handoff(
            name="writer",
            description="For writing and content creation",
            agent=writer_agent
        ),
    ]
)

# Add handoffs to agent
triage_agent.handoffs = handoff_config


# Guardrail example
def check_length(input_text: str) -> GuardrailResult:
    """Reject inputs over 1000 characters."""
    if len(input_text) > 1000:
        return GuardrailResult(passed=False, message="Input too long (max 1000 chars)")
    return GuardrailResult(passed=True)


input_guardrail = InputGuardrail(name="length_check", check=check_length)
guardrail_config = GuardrailConfig()
guardrail_config.add_input(input_guardrail)


# Memory example
memory = ConversationMemory()


def main():
    print("=== Multi-Agent System Demo ===\n")
    
    # Create system
    system = MultiAgentSystem(
        agents=[triage_agent, research_agent, writer_agent]
    )
    
    # Test guardrail
    print("1. Testing guardrail (500 char input - should pass):")
    passed, failures = guardrail_config.validate_input("x" * 500)
    print(f"   Passed: {passed}")
    
    print("\n2. Testing guardrail (1500 char input - should fail):")
    passed, failures = guardrail_config.validate_input("x" * 1500)
    print(f"   Passed: {passed}, Failures: {failures}")
    
    # Test memory
    print("\n3. Testing conversation memory:")
    memory.add_user("Hello, can you help me?")
    memory.add_assistant("Of course! How can I assist you today?")
    print(f"   Messages in memory: {len(memory)}")
    print(f"   OpenAI format: {memory.get_openai_format()}")
    
    # Test tools
    print("\n4. Testing tools:")
    tools = ToolCollection([weather_tool, search_tool, calc_tool])
    result = tools.execute("get_weather", location="Singapore")
    print(f"   Weather tool: {result.output}")
    result = tools.execute("calculator", expression="2 + 2")
    print(f"   Calculator tool: {result.output}")
    
    # Test handoffs
    print("\n5. Available handoffs from triage agent:")
    for h in triage_agent.handoffs.handoffs:
        print(f"   - {h.name}: {h.description}")
    
    print("\n=== Demo Complete ===")


if __name__ == "__main__":
    main()
