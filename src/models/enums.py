"""Enumerations for tool code generation and registration system."""

from enum import Enum


class EnvironmentMode(Enum):
    """Environment deployment modes for tool registration.

    DEVELOPMENT: Local server with localhost URLs for testing
    STAGING: Server with ngrok tunnel and public URLs for integration testing
    PRODUCTION: External server URLs for live deployment
    """
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


class RegistrationStatus(Enum):
    """Status of tool registration operations.

    PENDING: Registration not yet attempted
    SUCCESS: Successfully registered with Vapi platform
    FAILED: Registration failed with error details
    """
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"