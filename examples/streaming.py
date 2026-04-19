"""Example demonstrating streaming responses."""

from openai_agents_python import AgentStream
import asyncio


async def streaming_example():
    """Demonstrate streaming response pattern."""
    print("=== Streaming Demo ===\n")
    
    # Simulate chunks arriving
    async def generate_chunks():
        text = "This is a streaming response from the agent..."
        for char in text:
            yield char
            await asyncio.sleep(0.01)  # Simulate network delay
    
    # Create stream
    stream = AgentStream(chunks=generate_chunks())
    
    print("Streaming output: ", end="", flush=True)
    collected = ""
    async for chunk in stream:
        print(chunk, end="", flush=True)
        collected += chunk
    
    print(f"\n\nCollected: {collected}")
    print(f"Length: {len(collected)}")


if __name__ == "__main__":
    asyncio.run(streaming_example())
