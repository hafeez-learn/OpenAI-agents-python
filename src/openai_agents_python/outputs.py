"""Structured output parsing - return typed Pydantic models from agents."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Type

try:
    from pydantic import BaseModel, ValidationError
    HAS_PYDANTIC = True
except ImportError:
    HAS_PYDANTIC = False
    BaseModel = object


@dataclass
class StructuredOutput:
    """Wrapper for structured agent output."""
    
    data: Any
    raw_text: str
    success: bool
    parse_error: str | None = None


class OutputParser(ABC):
    """Abstract base for parsing agent outputs."""
    
    @abstractmethod
    def parse(self, text: str) -> StructuredOutput:
        """Parse raw text into structured output."""
        ...


class JsonParser(OutputParser):
    """Parse JSON from agent output."""
    
    def parse(self, text: str) -> StructuredOutput:
        """Extract and parse JSON from text."""
        import json
        import re
        
        # Try to find JSON in the text
        json_match = re.search(r'\{[^{}]*\}', text, re.DOTALL)
        if not json_match:
            # Try markdown code blocks
            code_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', text)
            if code_match:
                json_str = code_match.group(1)
            else:
                return StructuredOutput(
                    data=None,
                    raw_text=text,
                    success=False,
                    parse_error="No JSON found in output"
                )
        else:
            json_str = json_match.group(0) if json_match else text
        
        try:
            data = json.loads(json_str)
            return StructuredOutput(data=data, raw_text=text, success=True)
        except json.JSONDecodeError as e:
            return StructuredOutput(
                data=None,
                raw_text=text,
                success=False,
                parse_error=f"JSON parse error: {e}"
            )


class PydanticParser(OutputParser):
    """Parse agent output into a Pydantic model."""
    
    def __init__(self, model_class: Type[BaseModel]):
        if not HAS_PYDANTIC:
            raise ImportError("pydantic required. Install: pip install pydantic")
        self.model_class = model_class
    
    def parse(self, text: str) -> StructuredOutput:
        """Parse text into Pydantic model."""
        import json
        import re
        
        # Find JSON
        code_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', text)
        if code_match:
            json_str = code_match.group(1)
        else:
            json_match = re.search(r'\{[\s\S]*\}', text)
            json_str = json_match.group(0) if json_match else text
        
        try:
            data = json.loads(json_str)
            model = self.model_class(**data)
            return StructuredOutput(data=model, raw_text=text, success=True)
        except (json.JSONDecodeError, ValidationError) as e:
            return StructuredOutput(
                data=None,
                raw_text=text,
                success=False,
                parse_error=str(e)
            )


class MarkdownParser(OutputParser):
    """Parse structured markdown from agent output."""
    
    def parse(self, text: str) -> StructuredOutput:
        """Parse markdown sections into a dict."""
        import re
        
        sections = {}
        current_section = None
        current_content = []
        
        for line in text.split('\n'):
            header = re.match(r'^#+\s+(.+)$', line)
            if header:
                if current_section:
                    sections[current_section] = '\n'.join(current_content).strip()
                current_section = header.group(1).lower().replace(' ', '_')
                current_content = []
            else:
                current_content.append(line)
        
        if current_section:
            sections[current_section] = '\n'.join(current_content).strip()
        
        return StructuredOutput(
            data=sections if sections else None,
            raw_text=text,
            success=bool(sections)
        )


@dataclass
class StructuredAgentConfig:
    """Configuration for structured output agents."""
    
    parser: OutputParser
    max_retries: int = 3
    instructions_suffix: str | None = None  # Optional suffix to add to agent instructions
    
    def modify_instructions(self, base_instructions: str) -> str:
        """Add formatting instructions to agent prompt."""
        if self.instructions_suffix:
            return f"{base_instructions}\n\n{self.instructions_suffix}"
        return base_instructions
