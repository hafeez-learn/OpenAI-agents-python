"""Reusable prompt templates for common agent patterns."""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class PromptTemplate:
    """A reusable prompt template with variable interpolation.
    
    Attributes:
        name: Template identifier
        template: Template string with {variable} placeholders
        description: What this template is for
        variables: List of expected variable names
    """
    
    name: str
    template: str
    description: str = ""
    variables: list[str] = field(default_factory=list)
    
    def render(self, **kwargs) -> str:
        """Render the template with given variables.
        
        Args:
            **kwargs: Variable values to substitute
            
        Returns:
            Rendered prompt string
        """
        missing = set(self.variables) - set(kwargs.keys())
        if missing:
            raise ValueError(f"Missing template variables: {missing}")
        
        return self.template.format(**kwargs)
    
    def render_partial(self, **kwargs) -> str:
        """Render with partial variables (leave missing ones as placeholders)."""
        return self.template.format(**kwargs)
    
    def __repr__(self) -> str:
        return f"PromptTemplate(name={self.name!r}, variables={self.variables})"


# Pre-built templates
class AgentTemplates:
    """Common agent prompt templates."""
    
    @staticmethod
    def researcher(topic_var: str = "topic") -> PromptTemplate:
        """Template for a research agent."""
        return PromptTemplate(
            name="researcher",
            template="""You are a thorough research assistant. 

Your task is to research the following topic: {topic}

Provide:
1. Key definitions and background
2. Main points and sub-topics
3. Important facts and figures (if applicable)
4. Sources for further reading

Be comprehensive but concise. Use clear headings.""",
            variables=[topic_var]
        )
    
    @staticmethod
    def summarizer(content_var: str = "content") -> PromptTemplate:
        """Template for a summarization agent."""
        return PromptTemplate(
            name="summarizer",
            template="""You are an expert content summarizer.

Summarize the following content in a clear, concise manner:

{content}

Provide:
- A brief overview (2-3 sentences)
- Key takeaways (bullet points)
- Any important conclusions""",
            variables=[content_var]
        )
    
    @staticmethod
    def code_reviewer() -> PromptTemplate:
        """Template for a code review agent."""
        return PromptTemplate(
            name="code_reviewer",
            template="""You are an expert code reviewer.

Review the following code and provide feedback on:
1. Code quality and readability
2. Potential bugs or issues
3. Performance concerns
4. Security vulnerabilities
5. Suggestions for improvement

Be specific and constructive.

Code to review:
```{language}
{code}
```""",
            variables=["language", "code"]
        )
    
    @staticmethod
    def translator(target_lang_var: str = "target_language") -> PromptTemplate:
        """Template for a translation agent."""
        return PromptTemplate(
            name="translator",
            template="""You are a professional translator.

Translate the following text to {target_language}. 
Maintain the tone, style, and nuance of the original.
If there are idioms or cultural references, adapt them appropriately.

Original text:
{text}

Translation:""",
            variables=[target_lang_var, "text"]
        )
    
    @staticmethod
    def assistant(role_var: str = "role", task_var: str = "task") -> PromptTemplate:
        """Generic assistant template."""
        return PromptTemplate(
            name="assistant",
            template="""You are a {role}.

Help the user with the following task:

{task}

Provide a clear, helpful response. If you need more information, ask.""",
            variables=[role_var, task_var]
        )


@dataclass
class TemplateRegistry:
    """Registry for managing prompt templates."""
    
    templates: dict[str, PromptTemplate] = field(default_factory=dict)
    
    def register(self, template: PromptTemplate):
        """Register a template."""
        self.templates[template.name] = template
    
    def get(self, name: str) -> PromptTemplate | None:
        """Get a template by name."""
        return self.templates.get(name)
    
    def list_templates(self) -> list[str]:
        """List all registered template names."""
        return list(self.templates.keys())
    
    def create_agent(self, name: str, template: PromptTemplate, **template_vars) -> "Agent":
        """Create an agent from a template.
        
        Returns:
            Agent instance with rendered instructions.
        """
        from openai_agents_python.agent import Agent
        
        instructions = template.render(**template_vars)
        return Agent(name=name, instructions=instructions)
