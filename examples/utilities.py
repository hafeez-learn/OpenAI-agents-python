"""Example demonstrating file tools, batch processing, and async/webhook features."""

from openai_agents_python import (
    Agent,
    FileTools,
    BatchRunner,
    BatchConfig,
    Evaluator,
    TestCase,
    Validators,
    BenchmarkSuite,
    AsyncAgentRunner,
    HTTPWebhookSender,
    WebhookEvent,
    AgentPersistence,
    AgentRegistry,
)


def file_tools_example():
    """Demonstrate built-in file tools."""
    print("=== File Tools Example ===\n")
    
    # Create with custom config
    config = FileToolsConfig(
        allowed_directory=".",  # Only allow current dir
        max_file_size=10 * 1024 * 1024,
        blocked_extensions=[".exe", ".sh"]
    )
    
    file_tools = FileTools(config)
    
    # Get as individual tools
    tools = file_tools.get_tools()
    print(f"Available file tools: {[t.name for t in tools]}")
    
    # Get as a collection (for adding to agent)
    collection = file_tools.get_collection()
    print(f"Collection has {len(collection)} tools")
    print()


def batch_processing_example():
    """Demonstrate batch processing."""
    print("=== Batch Processing Example ===\n")
    
    runner = BatchRunner()  # Uses AgentRunner internally
    
    # Config with 3 workers and retry
    config = BatchConfig(max_workers=3, retry_failed=True, max_retries=2)
    runner = BatchRunner(config=config)
    
    print(f"Batch runner config: max_workers={runner.config.max_workers}")
    print()
    
    # Note: requires OPENAI_API_KEY to actually run
    print("To run with real API:")
    print("  export OPENAI_API_KEY='your-key'")
    print("  agent = Agent(name='processor', instructions='Process: {input}')")
    print("  result = runner.run_sync(agent, ['item1', 'item2', 'item3'])")
    print()


def evaluation_example():
    """Demonstrate evaluation harness."""
    print("=== Evaluation Harness Example ===\n")
    
    # Create test cases
    test_suite = BenchmarkSuite(
        name="customer_support",
        description="Customer support agent benchmark"
    )
    
    test_suite.add_test(TestCase(
        name="greeting",
        prompt="User says hello",
        expected="hello"
    ))
    
    test_suite.add_test(TestCase(
        name="farewell",
        prompt="User says goodbye",
        expected="goodbye"
    ))
    
    test_suite.add_test(TestCase(
        name="help_request",
        prompt="User asks for help",
        expected=Validators.contains_any("help", "assist", "support")
    ))
    
    print(f"Benchmark: {test_suite.name}")
    print(f"Tests: {[t.name for t in test_suite.test_cases]}")
    print()
    
    # Run evaluation
    evaluator = Evaluator()
    
    # Create dummy agent
    agent = Agent(
        name="support_agent",
        instructions="You are a helpful customer support agent."
    )
    
    print("Note: Requires OPENAI_API_KEY to run actual evaluation")
    print()


def async_webhook_example():
    """Demonstrate async runner with webhooks."""
    print("=== Async Runner & Webhooks Example ===\n")
    
    # Create async runner
    async_runner = AsyncAgentRunner()
    
    # Add webhook
    webhook = HTTPWebhookSender("https://example.com/webhook")
    async_runner.add_webhook(webhook)
    
    print("Async runner configured with webhook notifications")
    print()
    
    print("Usage:")
    print("  run = await async_runner.run_async(agent, 'long task')")
    print("  # Do other work...")
    print("  result = await async_runner.wait_for_completion(run.id)")
    print()


def persistence_example():
    """Demonstrate agent persistence."""
    print("=== Agent Persistence Example ===\n")
    
    # Create persistence layer
    store = AgentPersistence("./my_agents/")
    
    # Create agent
    agent = Agent(
        name="my_agent",
        instructions="You are a helpful assistant."
    )
    
    # Save
    path = store.save(agent, version="1.0")
    print(f"Saved agent to: {path}")
    
    # List saved agents
    names = store.list_agents()
    print(f"Saved agents: {names}")
    
    # Load
    loaded_agent, memory = store.load("my_agent")
    print(f"Loaded agent: {loaded_agent.name}")
    print()
    
    # Registry example
    registry = AgentRegistry()
    registry.register(agent)
    
    print(f"Registry has agents: {registry.list()}")


def main():
    print("=" * 60)
    print("OpenAI Agents Python - Utilities Demo")
    print("=" * 60)
    print()
    
    file_tools_example()
    batch_processing_example()
    evaluation_example()
    async_webhook_example()
    persistence_example()
    
    print("=" * 60)
    print("Demo Complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()
