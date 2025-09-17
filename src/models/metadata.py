"""Metadata models for Vapi function information."""

from typing import Dict, Any, Optional, Callable
from pydantic import BaseModel, Field, validator
import re
from urllib.parse import urlparse


class VapiFunctionMetadata(BaseModel):
    """Metadata extracted from @vapi_function decorated functions.

    This model captures all information needed to generate CreateFunctionToolDto
    objects and register them with the Vapi platform.
    """

    name: str = Field(..., description="Function name for tool registration")
    description: str = Field(..., description="Human-readable description for AI agent")
    parameters: Dict[str, Any] = Field(..., description="OpenAI function parameter schema")
    server_url: Optional[str] = Field(None, description="Override webhook URL for this function")
    original_function: Callable = Field(..., description="Reference to decorated function")
    module_path: str = Field(..., description="Module path where function is defined")

    class Config:
        """Pydantic configuration."""
        arbitrary_types_allowed = True  # Allow Callable type

    @validator('name')
    def validate_name(cls, v):
        """Validate that name is a valid Python identifier."""
        if not v:
            raise ValueError("Function name cannot be empty")
        if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', v):
            raise ValueError("Function name must be a valid Python identifier")
        return v

    @validator('description')
    def validate_description(cls, v):
        """Validate description is non-empty and informative."""
        if not v or not v.strip():
            raise ValueError("Description is required and cannot be empty")
        if len(v.strip()) < 5:
            raise ValueError("Description must be at least 5 characters long")
        return v.strip()

    @validator('parameters')
    def validate_parameters(cls, v):
        """Validate parameters follow OpenAI function schema format."""
        if not isinstance(v, dict):
            raise ValueError("Parameters must be a dictionary")

        # Check required OpenAI schema structure
        if "type" not in v:
            raise ValueError("Parameters schema must have 'type' field")

        if v["type"] != "object":
            raise ValueError("Parameters schema type must be 'object'")

        if "properties" not in v:
            raise ValueError("Parameters schema must have 'properties' field")

        if not isinstance(v["properties"], dict):
            raise ValueError("Parameters 'properties' must be a dictionary")

        # Validate each property
        for prop_name, prop_spec in v["properties"].items():
            if not isinstance(prop_spec, dict):
                raise ValueError(f"Property '{prop_name}' must be a dictionary")

            if "type" not in prop_spec:
                raise ValueError(f"Property '{prop_name}' must have 'type' field")

            valid_types = ["string", "number", "integer", "boolean", "array", "object"]
            if prop_spec["type"] not in valid_types:
                raise ValueError(f"Property '{prop_name}' has invalid type '{prop_spec['type']}'")

        return v

    @validator('server_url')
    def validate_server_url(cls, v):
        """Validate server URL format if provided."""
        if v is None:
            return v

        if not v or not v.strip():
            return None

        try:
            parsed = urlparse(v.strip())
            if not parsed.scheme or not parsed.netloc:
                raise ValueError("Server URL must be a complete HTTP/HTTPS URL")

            if parsed.scheme not in ['http', 'https']:
                raise ValueError("Server URL must use HTTP or HTTPS protocol")

            return v.strip()
        except Exception as e:
            raise ValueError(f"Invalid server URL format: {e}")

    @validator('module_path')
    def validate_module_path(cls, v):
        """Validate module path format."""
        if not v or not v.strip():
            raise ValueError("Module path cannot be empty")

        # Check for valid Python module path format
        parts = v.strip().split('.')
        for part in parts:
            if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', part):
                raise ValueError(f"Invalid module path component: '{part}'")

        return v.strip()

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary, excluding the original function."""
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.parameters,
            "server_url": self.server_url,
            "module_path": self.module_path
        }

    @property
    def endpoint_path(self) -> str:
        """Generate webhook endpoint path for this function."""
        # All functions use the single webhook endpoint
        return "/webhook/vapi"

    @property
    def webhook_url(self) -> str:
        """Generate complete webhook URL if server_url is available."""
        if not self.server_url:
            raise ValueError("Cannot generate webhook URL without server_url")

        base_url = self.server_url.rstrip('/')
        endpoint = self.endpoint_path
        return f"{base_url}{endpoint}"

    def __str__(self) -> str:
        """String representation for debugging."""
        return f"VapiFunctionMetadata(name='{self.name}', module='{self.module_path}')"

    def __repr__(self) -> str:
        """Detailed representation for debugging."""
        return (
            f"VapiFunctionMetadata("
            f"name='{self.name}', "
            f"description='{self.description[:50]}...', "
            f"module_path='{self.module_path}', "
            f"server_url='{self.server_url}'"
            f")"
        )