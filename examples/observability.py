"""Example demonstrating structured outputs, tracing, and templates."""

from openai_agents_python import (
    Agent,
    AgentRunner,
    JsonParser,
    MarkdownParser,
    PromptTemplate,
    AgentTemplates,
    TemplateRegistry,
    Trace,
    TraceCollector,
    get_collector,
    RunStatus,
)


def main():
    print("=== Structured Outputs, Tracing & Templates Demo ===\n")
    
    # ===== Structured Outputs =====
    print("1. Structured Outputs (JSON Parser):")
    
    parser = JsonParser()
    sample_text = '''
    Here's the weather data:
    ```json
    {"temperature": 25, "condition": "sunny", "humidity": 60}
    ```
    '''
    
    result = parser.parse(sample_text)
    print(f"   Parsed data: {result.data}")
    print(f"   Success: {result.success}")
    print()
    
    # Markdown parser
    print("2. Markdown Parser:")
    md_parser = MarkdownParser()
    md_text = '''
# Introduction
This is the intro section with some content.

# Main Points
Here are the key points discussed.

# Conclusion
This wraps up the document.
'''
    
    md_result = md_parser.parse(md_text)
    print(f"   Sections found: {list(md_result.data.keys()) if md_result.data else []}")
    print()
    
    # ===== Prompt Templates =====
    print("3. Prompt Templates:")
    
    # Use built-in researcher template
    researcher_tpl = AgentTemplates.researcher()
    print(f"   Template: {researcher_tpl.name}")
    print(f"   Variables: {researcher_tpl.variables}")
    
    rendered = researcher_tpl.render(topic="artificial intelligence")
    print(f"   Rendered (first 100 chars): {rendered[:100]}...")
    print()
    
    # Custom template
    custom_tpl = PromptTemplate(
        name="customer_support",
        template="""You are a helpful customer support agent for {company_name}.

Customer issue: {issue}

Respond with empathy and provide a solution.""",
        variables=["company_name", "issue"]
    )
    
    rendered = custom_tpl.render(
        company_name="Acme Corp",
        issue="Can't access my account"
    )
    print(f"   Custom template rendered: {rendered[:80]}...")
    print()
    
    # Template registry
    print("4. Template Registry:")
    registry = TemplateRegistry()
    registry.register(researcher_tpl)
    registry.register(custom_tpl)
    print(f"   Registered templates: {registry.list_templates()}")
    print()
    
    # ===== Tracing =====
    print("5. Tracing & Observability:")
    
    collector = get_collector()
    
    # Simulate a trace
    trace = Trace(
        id="trace-001",
        agent_name="researcher",
        prompt="What is machine learning?"
    )
    
    # Add spans
    api_span = trace.add_span("openai_api_call")
    # Simulate work
    import time
    time.sleep(0.1)
    api_span.finish()
    
    output_span = trace.add_span("parse_output")
    output_span.finish()
    
    trace.final_output = "Machine learning is..."
    trace.completed_at = trace.spans[-1].end_time
    trace.status = RunStatus.COMPLETED
    
    collector.add(trace)
    
    print(f"   Trace ID: {trace.id}")
    print(f"   Spans: {[s.name for s in trace.spans]}")
    print(f"   Duration: {trace.total_duration_ms():.1f}ms")
    print(f"   Status: {trace.status.value}")
    print()
    
    # Summary
    print("6. Trace Summary:")
    summary = collector.summary()
    print(f"   Total traces: {summary['total']}")
    print(f"   Success rate: {summary['success_rate']:.1%}")
    print(f"   Avg duration: {summary['avg_duration_ms']:.1f}ms")
    print()
    
    print("=== Demo Complete ===")


if __name__ == "__main__":
    main()
