"""Basic example of using OpenAI Agents Python."""

from openai_agents_python import Agent, MultiAgentSystem


def main():
    # Create agents with specific roles
    researcher = Agent(
        name="researcher",
        instructions="You research topics thoroughly and provide detailed findings."
    )
    
    writer = Agent(
        name="writer",
        instructions="You write clear, engaging content based on research provided."
    )
    
    # Create multi-agent system
    system = MultiAgentSystem(agents=[researcher, writer])
    
    # Run a task
    result = system.run("What is quantum computing?")
    print(result)


if __name__ == "__main__":
    main()
