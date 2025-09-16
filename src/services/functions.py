"""Function registry and execution service."""

import inspect
import asyncio
from typing import Dict, Callable, Any, Union


class FunctionRegistry:
    """Registry for managing and executing functions."""

    def __init__(self):
        """Initialize the function registry."""
        self.functions: Dict[str, Callable] = {}

    def register(self, name: str, func: Callable) -> None:
        """Register a function in the registry.

        Args:
            name: The name to register the function under
            func: The function to register
        """
        self.functions[name] = func

    def get(self, name: str) -> Callable | None:
        """Get a function by name.

        Args:
            name: The name of the function to retrieve

        Returns:
            The function if found, None otherwise
        """
        return self.functions.get(name)

    def execute(self, name: str, arguments: Dict[str, Any] | None) -> Any:
        """Execute a synchronous function.

        Args:
            name: The name of the function to execute
            arguments: The arguments to pass to the function

        Returns:
            The result of the function execution

        Raises:
            ValueError: If the function is not found
        """
        func = self.get(name)
        if func is None:
            raise ValueError(f"Function '{name}' not found")

        return func(arguments)

    async def execute_async(self, name: str, arguments: Dict[str, Any] | None) -> Any:
        """Execute an asynchronous function.

        Args:
            name: The name of the function to execute
            arguments: The arguments to pass to the function

        Returns:
            The result of the function execution

        Raises:
            ValueError: If the function is not found
        """
        func = self.get(name)
        if func is None:
            raise ValueError(f"Function '{name}' not found")

        return await func(arguments)

    def is_coroutine_function(self, name: str) -> bool:
        """Check if a function is a coroutine function.

        Args:
            name: The name of the function to check

        Returns:
            True if the function is a coroutine function, False otherwise

        Raises:
            ValueError: If the function is not found
        """
        func = self.get(name)
        if func is None:
            raise ValueError(f"Function '{name}' not found")

        return inspect.iscoroutinefunction(func)

    async def execute_function(self, name: str, arguments: Dict[str, Any] | None) -> str:
        """Execute a function (sync or async) and return formatted result.

        Args:
            name: The name of the function to execute
            arguments: The arguments to pass to the function

        Returns:
            Formatted result string: "Request received, called function: FUNCTION_NAME"

        Raises:
            ValueError: If the function is not found
        """
        func = self.get(name)
        if func is None:
            raise ValueError(f"Function '{name}' not found")

        # Ensure arguments is a dict for webhook functions
        if arguments is None:
            arguments = {}

        try:
            if inspect.iscoroutinefunction(func):
                result = await func(arguments)
            else:
                result = func(arguments)

            # Return the formatted response
            return f"Request received, called function: {name}"

        except Exception as e:
            # Re-raise the exception to be handled by the caller
            raise e


# Global function registry instance
function_registry = FunctionRegistry()