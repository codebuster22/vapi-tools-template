"""Configuration models for environment-specific deployment."""

from typing import Optional
from pathlib import Path
from pydantic import BaseModel, Field, validator
from urllib.parse import urlparse

from .enums import EnvironmentMode


class EnvironmentConfig(BaseModel):
    """Configuration for environment-specific deployment modes.

    This model encapsulates all settings needed to configure tool registration
    for different deployment environments (development, staging, production).
    """

    mode: EnvironmentMode = Field(..., description="Development, staging, or production")
    api_key: str = Field(..., description="Vapi platform API key")
    server_url: Optional[str] = Field(None, description="Base server URL for webhooks")
    port: int = Field(8000, description="Server port (dev/staging modes)")
    ngrok_token: Optional[str] = Field(None, description="Ngrok authentication token (staging)")
    output_dir: Path = Field(Path("./generated"), description="Directory for generated code")
    timeout: int = Field(30, description="Registration timeout per tool in seconds")
    scan_path: Path = Field(Path("./src"), description="Path to scan for @vapi_function decorators")

    class Config:
        """Pydantic configuration."""
        # use_enum_values = True  # Removed: This was causing enums to be stored as strings

    @validator('api_key')
    def validate_api_key(cls, v):
        """Validate API key is non-empty."""
        if not v or not v.strip():
            raise ValueError("API key is required and cannot be empty")

        # Basic format validation - Vapi keys typically have certain patterns
        v = v.strip()
        if len(v) < 10:
            raise ValueError("API key appears too short to be valid")

        return v

    @validator('port')
    def validate_port(cls, v):
        """Validate port is in valid range."""
        if not isinstance(v, int):
            raise ValueError("Port must be an integer")

        if not (1024 <= v <= 65535):
            raise ValueError("Port must be between 1024 and 65535")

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

            return v.strip().rstrip('/')  # Remove trailing slash
        except Exception as e:
            raise ValueError(f"Invalid server URL format: {e}")

    @validator('ngrok_token')
    def validate_ngrok_token(cls, v, values):
        """Validate ngrok token is provided when staging mode is used."""
        # Handle both string and enum values for mode
        mode_value = values.get('mode')
        if mode_value:
            # Convert to string for comparison if it's an enum
            if hasattr(mode_value, 'value'):
                mode_str = mode_value.value
            else:
                mode_str = str(mode_value).lower()

            # Check if staging mode requires ngrok token
            if mode_str in ['staging', 'stage']:
                if not v or not v.strip():
                    raise ValueError("Ngrok token is required for staging mode")

        return v.strip() if v else v

    @validator('output_dir')
    def validate_output_dir(cls, v):
        """Validate output directory is writable."""
        if isinstance(v, str):
            v = Path(v)

        # Create directory if it doesn't exist
        try:
            v.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            raise ValueError(f"Cannot create output directory '{v}': {e}")

        # Check if directory is writable
        if not v.is_dir():
            raise ValueError(f"Output path '{v}' is not a directory")

        # Test write permissions
        test_file = v / ".write_test"
        try:
            test_file.write_text("test")
            test_file.unlink()
        except Exception:
            raise ValueError(f"Output directory '{v}' is not writable")

        return v

    @validator('timeout')
    def validate_timeout(cls, v):
        """Validate timeout is reasonable."""
        if not isinstance(v, int) or v <= 0:
            raise ValueError("Timeout must be a positive integer")

        if v > 300:  # 5 minutes max
            raise ValueError("Timeout cannot exceed 300 seconds")

        return v

    @validator('scan_path')
    def validate_scan_path(cls, v):
        """Validate scan path exists."""
        if isinstance(v, str):
            v = Path(v)

        if not v.exists():
            raise ValueError(f"Scan path '{v}' does not exist")

        return v

    @property
    def requires_server_startup(self) -> bool:
        """Check if this configuration requires starting a local server."""
        return self.mode in [EnvironmentMode.DEVELOPMENT, EnvironmentMode.STAGING]

    @property
    def requires_ngrok(self) -> bool:
        """Check if this configuration requires ngrok tunnel."""
        return self.mode == EnvironmentMode.STAGING

    @property
    def effective_server_url(self) -> str:
        """Get the effective server URL for webhook registration."""
        if self.server_url:
            return self.server_url

        if self.mode == EnvironmentMode.DEVELOPMENT:
            return f"http://localhost:{self.port}"
        elif self.mode == EnvironmentMode.STAGING:
            # Ngrok URL will be determined at runtime
            raise ValueError("Ngrok URL must be set dynamically for staging mode")
        else:  # PRODUCTION
            raise ValueError("Server URL must be provided for production mode")

    def validate_for_mode(self) -> None:
        """Validate configuration is complete for the specified mode."""
        if self.mode == EnvironmentMode.STAGING and not self.ngrok_token:
            raise ValueError("Ngrok token is required for staging mode")

        if self.mode == EnvironmentMode.PRODUCTION and not self.server_url:
            raise ValueError("Server URL is required for production mode")

        # Additional mode-specific validation can be added here

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "mode": self.mode.value if isinstance(self.mode, EnvironmentMode) else self.mode,
            "api_key": "***redacted***",  # Don't expose API key
            "server_url": self.server_url,
            "port": self.port,
            "ngrok_token": "***redacted***" if self.ngrok_token else None,
            "output_dir": str(self.output_dir),
            "timeout": self.timeout,
            "scan_path": str(self.scan_path)
        }

    def __str__(self) -> str:
        """String representation for logging."""
        return f"EnvironmentConfig(mode={self.mode.value}, port={self.port})"

    def __repr__(self) -> str:
        """Detailed representation for debugging."""
        return (
            f"EnvironmentConfig("
            f"mode={self.mode.value}, "
            f"server_url='{self.server_url}', "
            f"port={self.port}, "
            f"output_dir='{self.output_dir}'"
            f")"
        )