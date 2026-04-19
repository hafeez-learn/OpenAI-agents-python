"""Built-in file handling tools for agents."""

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from openai_agents_python.tools import Tool, ToolCollection


def _read_file(path: str, max_lines: int = 1000) -> str:
    """Read contents of a file.
    
    Args:
        path: Path to the file to read
        max_lines: Maximum number of lines to read (default 1000)
    """
    try:
        p = Path(path).expanduser().resolve()
        if not p.exists():
            return f"Error: File not found: {path}"
        if not p.is_file():
            return f"Error: Not a file: {path}"
        
        with open(p, 'r', encoding='utf-8') as f:
            lines = []
            for i, line in enumerate(f):
                if i >= max_lines:
                    lines.append(f"\n... (truncated at {max_lines} lines)")
                    break
                lines.append(line)
        
        content = ''.join(lines)
        return f"File: {p}\nLines: {min(len(lines), max_lines)}\n\n{content}"
    except Exception as e:
        return f"Error reading file: {e}"


def _write_file(path: str, content: str, mode: str = "w") -> str:
    """Write content to a file.
    
    Args:
        path: Path to the file to write
        content: Content to write
        mode: Write mode - 'w' for overwrite, 'a' for append
    """
    try:
        p = Path(path).expanduser().resolve()
        
        # Security: prevent path traversal
        if '..' in path:
            return "Error: Path traversal not allowed"
        
        p.parent.mkdir(parents=True, exist_ok=True)
        
        with open(p, mode, encoding='utf-8') as f:
            f.write(content)
        
        action = "Appended to" if mode == 'a' else "Wrote"
        return f"{action}: {p}"
    except Exception as e:
        return f"Error writing file: {e}"


def _list_directory(path: str = ".") -> str:
    """List contents of a directory.
    
    Args:
        path: Path to the directory to list
    """
    try:
        p = Path(path).expanduser().resolve()
        if not p.exists():
            return f"Error: Directory not found: {path}"
        if not p.is_dir():
            return f"Error: Not a directory: {path}"
        
        items = []
        for item in sorted(p.iterdir()):
            suffix = "/" if item.is_dir() else ""
            items.append(f"  {item.name}{suffix}")
        
        if not items:
            return f"Empty directory: {p}"
        
        return f"Directory: {p}\n\n" + "\n".join(items)
    except Exception as e:
        return f"Error listing directory: {e}"


def _file_info(path: str) -> str:
    """Get information about a file.
    
    Args:
        path: Path to the file
    """
    try:
        p = Path(path).expanduser().resolve()
        if not p.exists():
            return f"Error: File not found: {path}"
        
        stat = p.stat()
        return (
            f"Path: {p}\n"
            f"Type: {'directory' if p.is_dir() else 'file'}\n"
            f"Size: {stat.st_size} bytes\n"
            f"Modified: {stat.st_mtime}\n"
            f"Created: {stat.st_ctime}"
        )
    except Exception as e:
        return f"Error getting file info: {e}"


def _search_files(directory: str, pattern: str, recursive: bool = False) -> str:
    """Search for files matching a pattern.
    
    Args:
        directory: Directory to search in
        pattern: Glob pattern to match (e.g., "*.py")
        recursive: Whether to search recursively
    """
    try:
        p = Path(directory).expanduser().resolve()
        if not p.exists():
            return f"Error: Directory not found: {directory}"
        if not p.is_dir():
            return f"Error: Not a directory: {directory}"
        
        if recursive:
            matches = list(p.rglob(pattern))
        else:
            matches = list(p.glob(pattern))
        
        if not matches:
            return f"No files matching '{pattern}' in {p}"
        
        results = []
        for m in matches[:50]:  # Limit to 50 results
            rel = m.relative_to(p) if not recursive else m
            results.append(f"  {rel}")
        
        return f"Found {len(results)} files matching '{pattern}':\n\n" + "\n".join(results)
    except Exception as e:
        return f"Error searching files: {e}"


def _read_json(path: str) -> str:
    """Read and parse a JSON file.
    
    Args:
        path: Path to the JSON file
    """
    try:
        p = Path(path).expanduser().resolve()
        with open(p, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        return json.dumps(data, indent=2)
    except json.JSONDecodeError as e:
        return f"Error: Invalid JSON: {e}"
    except Exception as e:
        return f"Error reading JSON: {e}"


def _write_json(path: str, data: str, indent: int = 2) -> str:
    """Write data to a JSON file.
    
    Args:
        path: Path to the JSON file
        data: JSON string or Python dict (as string) to write
        indent: Indentation spaces
    """
    try:
        p = Path(path).expanduser().resolve()
        p.parent.mkdir(parents=True, exist_ok=True)
        
        # Try to parse as JSON first
        try:
            parsed = json.loads(data)
        except json.JSONDecodeError:
            # If it's not JSON, treat it as a Python object repr
            parsed = data
        
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(parsed, f, indent=indent)
        
        return f"Wrote JSON to: {p}"
    except Exception as e:
        return f"Error writing JSON: {e}"


@dataclass
class FileToolsConfig:
    """Configuration for file tools.
    
    Attributes:
        allowed_directory: Only allow file operations within this directory
        max_file_size: Maximum file size in bytes (default 10MB)
        allowed_extensions: Only allow these extensions (e.g., [".py", ".txt"])
        blocked_extensions: Block these extensions
        allow_delete: Whether to allow file deletion
    """
    
    allowed_directory: str | None = None
    max_file_size: int = 10 * 1024 * 1024  # 10MB
    allowed_extensions: list[str] | None = None
    blocked_extensions: list[str] = [".exe", ".dll", ".so", ".bin", ".sh"]
    allow_delete: bool = False


class FileTools:
    """Collection of file operation tools for agents.
    
    Usage:
        file_tools = FileTools()
        
        # Add to an agent
        for tool in file_tools.get_tools():
            agent.add_tool(tool)
        
        # Or get as a collection
        collection = file_tools.get_collection()
        agent.tools = collection
    """
    
    def __init__(self, config: FileToolsConfig | None = None):
        self.config = config or FileToolsConfig()
    
    def _check_path(self, path: str) -> str | None:
        """Check if a path is allowed. Returns error message or None if allowed."""
        p = Path(path).expanduser().resolve()
        
        # Check allowed directory
        if self.config.allowed_directory:
            allowed = Path(self.config.allowed_directory).resolve()
            try:
                p.relative_to(allowed)
            except ValueError:
                return f"Error: Path '{path}' is outside allowed directory '{allowed}'"
        
        # Check extension
        suffix = p.suffix.lower()
        if self.config.blocked_extensions and suffix in self.config.blocked_extensions:
            return f"Error: Extension '{suffix}' is blocked"
        
        if self.config.allowed_extensions and suffix not in self.config.allowed_extensions:
            return f"Error: Extension '{suffix}' is not allowed"
        
        return None
    
    def _wrap_read(self, func, max_lines: int = 1000):
        """Wrap a file function with path checks."""
        def wrapped(path: str) -> str:
            error = self._check_path(path)
            if error:
                return error
            return func(path, max_lines)
        return wrapped
    
    def _wrap_write(self, func):
        """Wrap a write function with path checks."""
        def wrapped(path: str, content: str, mode: str = "w") -> str:
            error = self._check_path(path)
            if error:
                return error
            return func(path, content, mode)
        return wrapped
    
    def get_tools(self) -> list[Tool]:
        """Get all file tools as Tool instances."""
        return [
            Tool(
                name="read_file",
                description="Read contents of a file. Returns file contents or error.",
                function=self._wrap_read(_read_file),
                parameters={
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "description": "Path to the file to read"},
                        "max_lines": {"type": "integer", "description": "Maximum lines to read", "default": 1000}
                    },
                    "required": ["path"]
                }
            ),
            Tool(
                name="write_file",
                description="Write content to a file. WARNING: Overwrites existing content!",
                function=self._wrap_write(_write_file),
                parameters={
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "description": "Path to the file to write"},
                        "content": {"type": "string", "description": "Content to write"},
                        "mode": {"type": "string", "description": "Write mode: 'w' (overwrite) or 'a' (append)", "default": "w"}
                    },
                    "required": ["path", "content"]
                }
            ),
            Tool(
                name="list_directory",
                description="List contents of a directory.",
                function=lambda path=".": _list_directory(path),
                parameters={
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "description": "Directory path", "default": "."}
                    }
                }
            ),
            Tool(
                name="file_info",
                description="Get information about a file or directory.",
                function=lambda path: _file_info(path),
                parameters={
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "description": "Path to get info for"}
                    },
                    "required": ["path"]
                }
            ),
            Tool(
                name="search_files",
                description="Search for files matching a pattern in a directory.",
                function=lambda directory, pattern, recursive=False: _search_files(directory, pattern, recursive),
                parameters={
                    "type": "object",
                    "properties": {
                        "directory": {"type": "string", "description": "Directory to search in"},
                        "pattern": {"type": "string", "description": "Glob pattern (e.g., '*.py')"},
                        "recursive": {"type": "boolean", "description": "Search recursively", "default": False}
                    },
                    "required": ["directory", "pattern"]
                }
            ),
            Tool(
                name="read_json",
                description="Read and parse a JSON file.",
                function=lambda path: _read_json(path),
                parameters={
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "description": "Path to the JSON file"}
                    },
                    "required": ["path"]
                }
            ),
            Tool(
                name="write_json",
                description="Write data to a JSON file.",
                function=lambda path, data, indent=2: _write_json(path, data, indent),
                parameters={
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "description": "Path to the JSON file"},
                        "data": {"type": "string", "description": "JSON string to write"},
                        "indent": {"type": "integer", "description": "Indentation spaces", "default": 2}
                    },
                    "required": ["path", "data"]
                }
            ),
        ]
    
    def get_collection(self) -> ToolCollection:
        """Get all tools as a ToolCollection."""
        collection = ToolCollection()
        for tool in self.get_tools():
            collection.add(tool)
        return collection
