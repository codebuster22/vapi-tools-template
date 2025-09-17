"""Models for registration results and status tracking."""

from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field, validator
import re

from .enums import RegistrationStatus


class RegistrationResult(BaseModel):
    """Result of tool registration operation.

    This model captures the outcome of registering a single tool with
    the Vapi platform, including success/failure status and metadata.
    """

    tool_id: Optional[str] = Field(None, description="Vapi platform assigned tool ID")
    function_name: str = Field(..., description="Associated function name")
    status: RegistrationStatus = Field(..., description="Success, failed, or pending")
    error_message: Optional[str] = Field(None, description="Error details if failed")
    registered_at: datetime = Field(default_factory=datetime.now, description="Registration timestamp")

    class Config:
        """Pydantic configuration."""
        use_enum_values = True

    @validator('tool_id')
    def validate_tool_id(cls, v, values):
        """Validate tool ID format and consistency with status."""
        if v is None:
            return v

        if not v or not v.strip():
            return None

        # Validate UUID format for Vapi tool IDs
        uuid_pattern = r'^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$'
        if not re.match(uuid_pattern, v.strip().lower()):
            raise ValueError("Tool ID must be a valid UUID format")

        return v.strip()

    @validator('function_name')
    def validate_function_name(cls, v):
        """Validate function name is valid."""
        if not v or not v.strip():
            raise ValueError("Function name cannot be empty")

        if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', v.strip()):
            raise ValueError("Function name must be a valid identifier")

        return v.strip()

    @validator('error_message')
    def validate_error_message(cls, v, values):
        """Validate error message consistency with status."""
        if 'status' in values:
            status = values['status']
            if status == RegistrationStatus.FAILED and not v:
                raise ValueError("Error message is required when status is FAILED")
            if status != RegistrationStatus.FAILED and v:
                # Allow warning messages for partial success, but not required
                pass

        return v

    @classmethod
    def success(
        cls,
        tool_id: str,
        function_name: str,
        registered_at: Optional[datetime] = None
    ) -> "RegistrationResult":
        """Create a successful registration result.

        Args:
            tool_id: The Vapi platform tool ID
            function_name: Name of the registered function
            registered_at: Registration timestamp (defaults to now)

        Returns:
            RegistrationResult with SUCCESS status
        """
        return cls(
            tool_id=tool_id,
            function_name=function_name,
            status=RegistrationStatus.SUCCESS,
            registered_at=registered_at or datetime.now()
        )

    @classmethod
    def failure(
        cls,
        function_name: str,
        error_message: str,
        registered_at: Optional[datetime] = None
    ) -> "RegistrationResult":
        """Create a failed registration result.

        Args:
            function_name: Name of the function that failed to register
            error_message: Description of the failure
            registered_at: Attempt timestamp (defaults to now)

        Returns:
            RegistrationResult with FAILED status
        """
        return cls(
            function_name=function_name,
            status=RegistrationStatus.FAILED,
            error_message=error_message,
            registered_at=registered_at or datetime.now()
        )

    @classmethod
    def pending(
        cls,
        function_name: str,
        registered_at: Optional[datetime] = None
    ) -> "RegistrationResult":
        """Create a pending registration result.

        Args:
            function_name: Name of the function awaiting registration
            registered_at: Creation timestamp (defaults to now)

        Returns:
            RegistrationResult with PENDING status
        """
        return cls(
            function_name=function_name,
            status=RegistrationStatus.PENDING,
            registered_at=registered_at or datetime.now()
        )

    @property
    def is_success(self) -> bool:
        """Check if registration was successful."""
        return self.status == RegistrationStatus.SUCCESS

    @property
    def is_failed(self) -> bool:
        """Check if registration failed."""
        return self.status == RegistrationStatus.FAILED

    @property
    def is_pending(self) -> bool:
        """Check if registration is pending."""
        return self.status == RegistrationStatus.PENDING

    @property
    def has_tool_id(self) -> bool:
        """Check if result includes a valid tool ID."""
        return self.tool_id is not None and len(self.tool_id.strip()) > 0

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "tool_id": self.tool_id,
            "function_name": self.function_name,
            "status": self.status.value if isinstance(self.status, RegistrationStatus) else self.status,
            "error_message": self.error_message,
            "registered_at": self.registered_at.isoformat()
        }

    def to_summary_dict(self) -> dict:
        """Convert to summary dictionary for display."""
        summary = {
            "function_name": self.function_name,
            "status": self.status.value if isinstance(self.status, RegistrationStatus) else self.status
        }

        if self.is_success and self.tool_id:
            summary["tool_id"] = self.tool_id
        elif self.is_failed and self.error_message:
            summary["error"] = self.error_message

        return summary

    def __str__(self) -> str:
        """String representation for logging."""
        if self.is_success:
            return f"✅ {self.function_name}: {self.tool_id}"
        elif self.is_failed:
            return f"❌ {self.function_name}: {self.error_message}"
        else:
            return f"⏳ {self.function_name}: pending"

    def __repr__(self) -> str:
        """Detailed representation for debugging."""
        return (
            f"RegistrationResult("
            f"function_name='{self.function_name}', "
            f"status={self.status.value if isinstance(self.status, RegistrationStatus) else self.status}, "
            f"tool_id='{self.tool_id}', "
            f"error_message='{self.error_message}'"
            f")"
        )