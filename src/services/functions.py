"""Function registry and execution service."""

import inspect
import asyncio
import json
from typing import Dict, Callable, Any, Union, List, Optional
from .vapi_schema import get_function_schema, export_functions_schema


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

    def list_functions(self) -> List[str]:
        """List all registered function names.

        Returns:
            List of registered function names
        """
        return list(self.functions.keys())

    def get_vapi_schemas(self, server_url: str) -> List[Dict[str, Any]]:
        """Get Vapi schemas for all registered functions with @vapi_function decorator.

        Args:
            server_url: Webhook server URL (required)

        Returns:
            List of Vapi-compatible function schemas
        """
        schemas = []
        for func in self.functions.values():
            schema = get_function_schema(func, server_url)
            if schema:
                schemas.append(schema)
        return schemas

    def export_vapi_schemas(
        self,
        server_url: str,
        output_file: Optional[str] = None,
        output_dir: Optional[str] = None
    ) -> tuple[List[Dict[str, Any]], str]:
        """Export Vapi schemas for all registered functions.

        Args:
            server_url: Webhook server URL (required)
            output_file: Optional specific file path (overrides output_dir)
            output_dir: Optional directory for output (default: "tool_schemas")

        Returns:
            Tuple of (list of schemas, path to saved file)
        """
        schemas, output_path = export_functions_schema(
            list(self.functions.values()),
            server_url,
            output_file,
            output_dir
        )
        return schemas, str(output_path)

    def get_function_info(self) -> Dict[str, Dict[str, Any]]:
        """Get detailed information about all registered functions.

        Returns:
            Dictionary with function names as keys and info as values
        """
        info = {}
        for name, func in self.functions.items():
            func_info = {
                "name": name,
                "is_async": inspect.iscoroutinefunction(func),
                "has_vapi_schema": hasattr(func, '_vapi_function'),
                "signature": str(inspect.signature(func)),
                "docstring": func.__doc__
            }

            # Add Vapi schema if available
            if hasattr(func, '_vapi_function'):
                vapi_func = func._vapi_function
                func_info["vapi_info"] = {
                    "name": vapi_func.name,
                    "description": vapi_func.description,
                    "parameter_count": len(vapi_func.parameters),
                    "required_params": [p.name for p in vapi_func.parameters if p.required],
                    "strict": vapi_func.strict,
                    "async_execution": vapi_func.async_execution
                }

            info[name] = func_info

        return info


# Global function registry instance
function_registry = FunctionRegistry()