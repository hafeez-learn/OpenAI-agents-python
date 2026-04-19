"""MCP (Model Context Protocol) client support.

This module provides integration with MCP servers, allowing agents
to use tools from any MCP-compatible server.
"""

import json
import subprocess
from dataclasses import dataclass, field
from typing import Any, AsyncIterator
import asyncio


@dataclass
class MCPServerConfig:
    """Configuration for an MCP server.
    
    Attributes:
        name: Display name for this server
        command: Command to start the server (e.g., ["npx", "mcp-server-something"])
        args: Arguments to pass to the command
        env: Environment variables for the server process
    """
    
    name: str
    command: str
    args: list[str] = field(default_factory=list)
    env: dict[str, str] = field(default_factory=dict)
    
    def to_subprocess_kwargs(self) -> dict:
        """Convert to subprocess arguments."""
        kwargs = {
            "args": [self.command] + self.args,
            "env": {**self.env},
            "stdin": subprocess.PIPE,
            "stdout": subprocess.PIPE,
            "stderr": subprocess.PIPE,
        }
        return kwargs


class MCPClient:
    """Client for connecting to MCP servers.
    
    This implements the MCP protocol over stdio for communicating
    with MCP servers.
    
    Usage:
        config = MCPServerConfig(
            name="filesystem",
            command="npx",
            args=["mcp-server-filesystem", "/path/to/allowed/dir"]
        )
        
        client = MCPClient(config)
        client.start()
        
        # List available tools
        tools = client.list_tools()
        
        # Call a tool
        result = client.call_tool("read_file", {"path": "/tmp/test.txt"})
        
        client.stop()
    """
    
    def __init__(self, config: MCPServerConfig):
        self.config = config
        self._process: subprocess.Popen | None = None
        self._request_id = 0
        self._lock = asyncio.Lock()
        self._initialized = False
        self._capabilities: dict[str, Any] = {}
    
    def start(self):
        """Start the MCP server process."""
        if self._process is not None:
            return
        
        kwargs = self.config.to_subprocess_kwargs()
        self._process = subprocess.Popen(**kwargs)
        
        # Send initialize request
        response = self._send_sync({"jsonrpc": "2.0", "method": "initialize", "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "openai-agents-python", "version": "0.4.0"}
        }})
        
        if response and "result" in response:
            self._initialized = True
            self._capabilities = response["result"].get("capabilities", {})
    
    def _send_sync(self, message: dict) -> dict | None:
        """Send a message and wait for response (sync version)."""
        if self._process is None:
            return None
        
        msg_str = json.dumps(message) + "\n"
        self._process.stdin.write(msg_str.encode())
        self._process.stdin.flush()
        
        # Read response line
        import select
        if select.select([self._process.stdout], [], [], 10.0)[0]:
            response_line = self._process.stdout.readline()
            if response_line:
                return json.loads(response_line)
        
        return None
    
    async def _send_async(self, message: dict) -> dict | None:
        """Send a message and wait for response (async version)."""
        if self._process is None:
            return None
        
        msg_str = json.dumps(message) + "\n"
        
        async with self._lock:
            self._request_id += 1
            message["id"] = self._request_id
            
            self._process.stdin.write(msg_str.encode())
            self._process.stdin.flush()
            
            # Read response line
            loop = asyncio.get_event_loop()
            reader = asyncio.create_task(
                loop.run_in_pipe(lambda: self._process.stdout)
            )
            
            # Simple approach - read one line
            import select
            if select.select([self._process.stdout], [], [], 10.0)[0]:
                response_line = self._process.stdout.readline()
                if response_line:
                    return json.loads(response_line)
        
        return None
    
    def stop(self):
        """Stop the MCP server process."""
        if self._process:
            self._process.terminate()
            self._process.wait(timeout=5)
            self._process = None
            self._initialized = False
    
    def list_tools(self) -> list[dict[str, Any]]:
        """List available tools from the MCP server.
        
        Returns:
            List of tool definitions in OpenAI tools format
        """
        if not self._initialized:
            self.start()
        
        response = self._send_sync({
            "jsonrpc": "2.0",
            "method": "tools/list",
            "params": {}
        })
        
        if response and "result" in response:
            return response["result"].get("tools", [])
        
        return []
    
    def call_tool(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """Call a tool on the MCP server.
        
        Args:
            tool_name: Name of the tool to call
            arguments: Tool arguments as a dict
        
        Returns:
            Tool result dict with content
        """
        if not self._initialized:
            self.start()
        
        response = self._send_sync({
            "jsonrpc": "2.0",
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": arguments
            }
        })
        
        if response and "result" in response:
            return response["result"]
        
        return {"error": "No response from MCP server"}
    
    @property
    def is_running(self) -> bool:
        """Check if the server process is running."""
        return self._process is not None and self._process.poll() is None


class MCPToolCollection:
    """Convert MCP tools to openai-agents-python tools.
    
    Usage:
        mcp_client = MCPClient(server_config)
        mcp_client.start()
        
        collection = MCPToolCollection(mcp_client)
        
        # Now you can add these to an agent
        for tool in collection.get_tools():
            agent.add_tool(tool)
    """
    
    def __init__(self, mcp_client: MCPClient):
        self.client = mcp_client
        self._cache: list[dict[str, Any]] | None = None
    
    def get_tools(self) -> list["Tool"]:
        """Get all MCP tools as openai-agents-python Tool instances."""
        from openai_agents_python.tools import Tool
        
        if self._cache is None:
            self._cache = self.client.list_tools()
        
        tools = []
        for mcp_tool in self._cache:
            tool = Tool(
                name=mcp_tool["name"],
                description=mcp_tool.get("description", ""),
                function=lambda **kwargs: self.client.call_tool(mcp_tool["name"], kwargs),
                parameters=mcp_tool.get("inputSchema", {})
            )
            tools.append(tool)
        
        return tools
    
    def refresh(self):
        """Refresh the tool cache."""
        self._cache = None


@dataclass
class MCPMultiServerConfig:
    """Configuration for multiple MCP servers."""
    
    servers: list[MCPServerConfig] = field(default_factory=list)


class MCPMultiClient:
    """Client for managing multiple MCP server connections.
    
    Usage:
        config = MCPMultiServerConfig(servers=[
            MCPServerConfig(name="filesystem", command="npx", args=["mcp-server-filesystem"]),
            MCPServerConfig(name="github", command="npx", args=["mcp-server-github"]),
        ])
        
        multi = MCPMultiClient(config)
        multi.start_all()
        
        # Get tools from all servers
        all_tools = multi.get_all_tools()
        
        multi.stop_all()
    """
    
    def __init__(self, config: MCPMultiServerConfig):
        self.config = config
        self._clients: dict[str, MCPClient] = {}
    
    def start_all(self):
        """Start all MCP servers."""
        for server_config in self.config.servers:
            client = MCPClient(server_config)
            client.start()
            self._clients[server_config.name] = client
    
    def stop_all(self):
        """Stop all MCP servers."""
        for client in self._clients.values():
            client.stop()
        self._clients.clear()
    
    def get_client(self, name: str) -> MCPClient | None:
        """Get a specific server client by name."""
        return self._clients.get(name)
    
    def get_all_tools(self) -> list["Tool"]:
        """Get tools from all servers."""
        from openai_agents_python.tools import Tool
        
        all_tools = []
        for client in self._clients.values():
            collection = MCPToolCollection(client)
            all_tools.extend(collection.get_tools())
        
        return all_tools
    
    def __len__(self) -> int:
        return len(self._clients)
    
    def __repr__(self) -> str:
        return f"MCPMultiClient(servers={list(self._clients.keys())})"
