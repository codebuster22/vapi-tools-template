"""Dummy functions for testing Vapi integration."""

from typing import Dict, Any


def sync_dummy_function(arguments: Dict[str, Any]) -> str:
    """Synchronous dummy function for testing.

    Args:
        arguments: Function arguments (ignored)

    Returns:
        The function name as a string
    """
    return "sync_dummy_function"


async def async_dummy_function_1(arguments: Dict[str, Any]) -> str:
    """Asynchronous dummy function #1 for testing.

    Args:
        arguments: Function arguments (ignored)

    Returns:
        The function name as a string
    """
    return "async_dummy_function_1"


async def async_dummy_function_2(arguments: Dict[str, Any]) -> str:
    """Asynchronous dummy function #2 for testing.

    Args:
        arguments: Function arguments (ignored)

    Returns:
        The function name as a string
    """
    return "async_dummy_function_2"