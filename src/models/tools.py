"""Models for generated tools and their registration data."""

from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, validator
from vapi import CreateFunctionToolDto
from vapi.types.open_ai_function import OpenAiFunction
from vapi.types.server import Server


class GeneratedTool(BaseModel):
    """Represents a generated CreateFunctionToolDto ready for registration.

    This model wraps a Vapi SDK CreateFunctionToolDto object along with
    metadata needed for registration tracking and webhook management.
    """

    function_name: str = Field(..., description="Tool function name")
    dto_object: CreateFunctionToolDto = Field(..., description="Vapi SDK DTO object")
    webhook_endpoint: str = Field(..., description="Complete webhook URL")
    registration_id: Optional[str] = Field(None, description="Vapi platform tool ID after registration")

    class Config:
        """Pydantic configuration."""
        arbitrary_types_allowed = True  # Allow CreateFunctionToolDto type

    @validator('function_name')
    def validate_function_name(cls, v):
        """Validate function name is non-empty and valid."""
        if not v or not v.strip():
            raise ValueError("Function name cannot be empty")

        import re
        if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', v.strip()):
            raise ValueError("Function name must be a valid identifier")

        return v.strip()

    @validator('webhook_endpoint')
    def validate_webhook_endpoint(cls, v):
        """Validate webhook endpoint is a complete URL."""
        if not v or not v.strip():
            raise ValueError("Webhook endpoint cannot be empty")

        from urllib.parse import urlparse
        try:
            parsed = urlparse(v.strip())
            if not parsed.scheme or not parsed.netloc:
                raise ValueError("Webhook endpoint must be a complete HTTP/HTTPS URL")

            if parsed.scheme not in ['http', 'https']:
                raise ValueError("Webhook endpoint must use HTTP or HTTPS protocol")

            return v.strip()
        except Exception as e:
            raise ValueError(f"Invalid webhook endpoint format: {e}")

    @validator('registration_id')
    def validate_registration_id(cls, v):
        """Validate registration ID format if provided."""
        if v is None:
            return v

        if not v or not v.strip():
            return None

        # Vapi tool IDs are typically UUID format
        import re
        uuid_pattern = r'^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$'
        if not re.match(uuid_pattern, v.strip().lower()):
            raise ValueError("Registration ID must be a valid UUID format")

        return v.strip()

    @classmethod
    def from_metadata(
        cls,
        metadata: Dict[str, Any],
        server_base_url: str
    ) -> "GeneratedTool":
        """Create GeneratedTool from function metadata.

        Args:
            metadata: Function metadata dictionary with name, description, parameters, etc.
            server_base_url: Base URL for webhook endpoints

        Returns:
            GeneratedTool instance ready for registration
        """
        function_name = metadata["name"]
        endpoint_path = metadata.get("endpoint_path", f"/api/v1/webhook/{function_name.replace('_', '-')}")

        # Construct webhook URL
        webhook_url = f"{server_base_url.rstrip('/')}{endpoint_path}"

        # Create OpenAI function specification
        openai_function = OpenAiFunction(
            name=function_name,
            description=metadata["description"],
            parameters=metadata["parameters"]
        )

        # Create server specification
        server = Server(url=webhook_url)

        # Create Vapi DTO
        dto = CreateFunctionToolDto(
            function=openai_function,
            server=server
        )

        return cls(
            function_name=function_name,
            dto_object=dto,
            webhook_endpoint=webhook_url
        )

    @property
    def is_registered(self) -> bool:
        """Check if this tool has been registered with Vapi."""
        return self.registration_id is not None

    @property
    def openai_function(self) -> OpenAiFunction:
        """Get the OpenAI function specification."""
        return self.dto_object.function

    @property
    def server_config(self) -> Server:
        """Get the server configuration."""
        return self.dto_object.server

    def mark_as_registered(self, tool_id: str) -> None:
        """Mark this tool as registered with the given ID."""
        self.registration_id = tool_id

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "function_name": self.function_name,
            "webhook_endpoint": self.webhook_endpoint,
            "registration_id": self.registration_id,
            "openai_function": {
                "name": self.openai_function.name,
                "description": self.openai_function.description,
                "parameters": self.openai_function.parameters
            },
            "server": {
                "url": self.server_config.url
            }
        }

    def __str__(self) -> str:
        """String representation for logging."""
        status = "registered" if self.is_registered else "pending"
        return f"GeneratedTool(name='{self.function_name}', status={status})"

    def __repr__(self) -> str:
        """Detailed representation for debugging."""
        return (
            f"GeneratedTool("
            f"function_name='{self.function_name}', "
            f"webhook_endpoint='{self.webhook_endpoint}', "
            f"registration_id='{self.registration_id}'"
            f")"
        )