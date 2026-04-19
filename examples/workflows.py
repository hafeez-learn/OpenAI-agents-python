"""Example demonstrating workflows and error handling."""

from openai_agents_python import (
    Agent,
    AgentRunner,
    SequentialWorkflow,
    WorkflowStep,
    RetryConfig,
    ResultValidator,
    AgentWithRetry,
    ValidationRules,
)


def main():
    print("=== Workflows & Error Handling Demo ===\n")
    
    # Note: Requires OPENAI_API_KEY environment variable
    # export OPENAI_API_KEY="your-key-here"
    
    try:
        runner = AgentRunner()
    except ImportError:
        print("Error: openai package not installed")
        print("Run: pip install openai")
        return
    
    # Create a research -> write -> validate pipeline
    researcher = Agent(
        name="researcher",
        instructions="Research the given topic and provide key facts."
    )
    
    writer = Agent(
        name="writer",
        instructions="Write a concise paragraph based on the research provided."
    )
    
    editor = Agent(
        name="editor",
        instructions="Polish and improve the text provided."
    )
    
    # Create workflow
    workflow = SequentialWorkflow(name="content_pipeline")
    
    workflow.add_step(WorkflowStep(
        name="research",
        agent=researcher,
        description="Research the topic"
    ))
    
    workflow.add_step(WorkflowStep(
        name="write",
        agent=writer,
        description="Write initial draft"
    ))
    
    workflow.add_step(WorkflowStep(
        name="edit",
        agent=editor,
        description="Polish the text"
    ))
    
    print("1. Sequential Workflow:")
    print(f"   {workflow}")
    print()
    
    # Validation example
    validator = ResultValidator()
    validator.add_rule(ValidationRules.min_length(50))
    validator.add_rule(ValidationRules.max_length(500))
    validator.add_rule(ValidationRules.not_empty())
    
    print("2. Result Validator rules:")
    for rule in validator.rules:
        print(f"   - {rule.name}")
    print()
    
    # Retry config example
    retry_config = RetryConfig(
        max_attempts=3,
        initial_delay=1.0,
        backoff_multiplier=2.0
    )
    
    print("3. Retry Configuration:")
    print(f"   Max attempts: {retry_config.max_attempts}")
    print(f"   Initial delay: {retry_config.initial_delay}s")
    print(f"   Backoff multiplier: {retry_config.backoff_multiplier}")
    print(f"   Delay sequence: ", end="")
    for i in range(1, 4):
        print(f"{retry_config.get_delay(i)}s ", end="")
    print()
    print()
    
    # Wrap with retry
    retry_runner = AgentWithRetry(runner, retry_config, validator)
    
    print("4. Agent with retry wrapper ready")
    print("   (Will retry up to 3 times with exponential backoff)")
    print()
    
    print("=== Demo Complete ===")
    print("\nTo run with real API calls, set OPENAI_API_KEY environment variable:")
    print("  export OPENAI_API_KEY='your-key'")
    print("  python examples/workflows.py")


if __name__ == "__main__":
    main()
