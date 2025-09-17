"""Dummy functions for testing Vapi integration."""

from typing import Dict, Any
from src.services.vapi_schema import vapi_function

@vapi_function()
def sync_dummy_function(arguments: Dict[str, Any] = None) -> str:
    """Synchronous dummy function for testing.

    Args:
        arguments: Optional object inputs

    Returns:
        The function name as a string
    """
    return "sync_dummy_function"

@vapi_function()
async def async_dummy_function_1(arguments: Dict[str, Any] = None) -> str:
    """Asynchronous dummy function #1 for testing.

    Args:
        arguments: Optional object inputs

    Returns:
        The function name as a string
    """
    return "async_dummy_function_1"

@vapi_function()
async def async_dummy_function_2(arguments: Dict[str, Any] = None) -> str:
    """Asynchronous dummy function #2 for testing.

    Args:
        arguments: Optional object inputs

    Returns:
        The function name as a string
    """
    return "async_dummy_function_2"