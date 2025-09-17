"""Generated tool registration module: generated_tools

This module was automatically generated from @vapi_function decorated functions.
It contains CreateFunctionToolDto objects and registration functions for Vapi platform.

Generated at: 2025-09-17T16:18:00.386681
Functions discovered: 3

🤖 Generated with Claude Code auto-agent
"""

from typing import List, Dict, Any, Optional
from vapi import Vapi, CreateFunctionToolDto
from vapi.types.open_ai_function import OpenAiFunction
from vapi.types.server import Server
import asyncio
from datetime import datetime
import os
import logging

logger = logging.getLogger(__name__)

# Generated from @vapi_function decorated functions
TOOL_METADATA = [   {   'description': 'Asynchronous dummy function #1 for testing.',
        'endpoint_path': '/webhook/vapi',
        'module_path': 'src.services.dummy_functions',
        'name': 'async_dummy_function_1',
        'parameters': {   'properties': {   'arguments': {   'description': 'Optional object '
                                                                            'inputs',
                                                             'type': 'object'}},
                          'required': [],
                          'type': 'object'},
        'server_url': None,
        'webhook_url': 'https://ea58a8e8f672.ngrok-free.app/webhook/vapi'},
    {   'description': 'Asynchronous dummy function #2 for testing.',
        'endpoint_path': '/webhook/vapi',
        'module_path': 'src.services.dummy_functions',
        'name': 'async_dummy_function_2',
        'parameters': {   'properties': {   'arguments': {   'description': 'Optional object '
                                                                            'inputs',
                                                             'type': 'object'}},
                          'required': [],
                          'type': 'object'},
        'server_url': None,
        'webhook_url': 'https://ea58a8e8f672.ngrok-free.app/webhook/vapi'},
    {   'description': 'Synchronous dummy function for testing.',
        'endpoint_path': '/webhook/vapi',
        'module_path': 'src.services.dummy_functions',
        'name': 'sync_dummy_function',
        'parameters': {   'properties': {   'arguments': {   'description': 'Optional object '
                                                                            'inputs',
                                                             'type': 'object'}},
                          'required': [],
                          'type': 'object'},
        'server_url': None,
        'webhook_url': 'https://ea58a8e8f672.ngrok-free.app/webhook/vapi'}]

def generate_tools(server_base_url: str) -> List[CreateFunctionToolDto]:
    """Generate CreateFunctionToolDto objects for all discovered functions.

    Args:
        server_base_url: Base URL for webhook server endpoints

    Returns:
        List of CreateFunctionToolDto objects ready for registration
    """
    if not server_base_url:
        raise ValueError("server_base_url is required")

    # Ensure URL doesn't end with slash
    base_url = server_base_url.rstrip('/')
    tools = []

    logger.info(f"Generating {len(TOOL_METADATA)} tools with base URL: {base_url}")

    for metadata in TOOL_METADATA:
        try:
            # Create OpenAI function specification
            openai_function = OpenAiFunction(
                name=metadata["name"],
                description=metadata["description"],
                parameters=metadata["parameters"]
            )

            # Create server specification with complete webhook URL
            webhook_url = f"{base_url}{metadata['endpoint_path']}"
            server = Server(url=webhook_url)

            # Create Vapi tool DTO
            tool = CreateFunctionToolDto(
                function=openai_function,
                server=server
            )

            tools.append(tool)
            logger.debug(f"Generated tool: {metadata['name']} -> {webhook_url}")

        except Exception as e:
            logger.error(f"Error generating tool for {metadata.get('name', 'unknown')}: {e}")
            continue

    logger.info(f"Successfully generated {len(tools)} tool DTOs")
    return tools


async def register_tools(
    api_key: str,
    server_base_url: str,
    timeout: int = 30
) -> List[Dict[str, Any]]:
    """Register all tools with Vapi platform asynchronously.

    Args:
        api_key: Vapi platform API key
        server_base_url: Base URL for webhook server
        timeout: Registration timeout per tool in seconds

    Returns:
        List of registration results with tool IDs and status
    """
    if not api_key or not api_key.strip():
        raise ValueError("API key is required")

    if not server_base_url or not server_base_url.strip():
        raise ValueError("Server base URL is required")

    logger.info(f"Starting tool registration with Vapi platform")
    logger.info(f"Tools to register: {len(TOOL_METADATA)}")
    logger.info(f"Server base URL: {server_base_url}")

    # Initialize Vapi client
    try:
        client = Vapi(token=api_key.strip())
        logger.debug("Vapi client initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize Vapi client: {e}")
        raise

    # Generate tools
    tools = generate_tools(server_base_url)
    results = []

    # Register each tool sequentially to avoid rate limits
    for i, tool in enumerate(tools):
        metadata = TOOL_METADATA[i]
        function_name = metadata["name"]

        logger.info(f"Registering tool {i+1}/{len(tools)}: {function_name}")

        try:
            # Register tool with timeout
            result = await asyncio.wait_for(
                asyncio.create_task(_register_single_tool(client, tool)),
                timeout=timeout
            )

            # Success result
            registration_result = {
                "tool_id": result.id if hasattr(result, 'id') else str(result),
                "function_name": function_name,
                "status": "success",
                "error_message": None,
                "registered_at": datetime.now().isoformat(),
                "webhook_url": f"{server_base_url.rstrip('/')}{metadata['endpoint_path']}"
            }

            logger.info(f"✅ Successfully registered {function_name}: {registration_result['tool_id']}")

        except asyncio.TimeoutError:
            registration_result = {
                "tool_id": None,
                "function_name": function_name,
                "status": "failed",
                "error_message": f"Registration timeout after {timeout} seconds",
                "registered_at": datetime.now().isoformat(),
                "webhook_url": f"{server_base_url.rstrip('/')}{metadata['endpoint_path']}"
            }
            logger.error(f"❌ Timeout registering {function_name}")

        except Exception as e:
            registration_result = {
                "tool_id": None,
                "function_name": function_name,
                "status": "failed",
                "error_message": str(e),
                "registered_at": datetime.now().isoformat(),
                "webhook_url": f"{server_base_url.rstrip('/')}{metadata['endpoint_path']}"
            }
            logger.error(f"❌ Failed to register {function_name}: {e}")

        results.append(registration_result)

        # Small delay between registrations to be gentle on API
        if i < len(tools) - 1:
            await asyncio.sleep(0.5)

    # Log summary
    successful = sum(1 for r in results if r["status"] == "success")
    failed = len(results) - successful

    logger.info(f"Registration complete: {successful} successful, {failed} failed")

    return results


async def _register_single_tool(client: Vapi, tool: CreateFunctionToolDto):
    """Register a single tool with Vapi client.

    Args:
        client: Vapi client instance
        tool: Tool DTO to register

    Returns:
        Registration result from Vapi API
    """
    # Use asyncio to handle potentially blocking client call
    # Fix: Pass tool as 'request' parameter, not positional argument
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, lambda: client.tools.create(request=tool))


def get_tool_metadata() -> List[Dict[str, Any]]:
    """Get metadata about discovered functions without requiring registration.

    Returns:
        List of function metadata dictionaries
    """
    return [metadata.copy() for metadata in TOOL_METADATA]


def get_function_names() -> List[str]:
    """Get list of function names available for registration.

    Returns:
        List of function names
    """
    return [metadata["name"] for metadata in TOOL_METADATA]


def get_webhook_endpoints(server_base_url: str) -> Dict[str, str]:
    """Get mapping of function names to webhook URLs.

    Args:
        server_base_url: Base URL for webhook server

    Returns:
        Dictionary mapping function names to webhook URLs
    """
    base_url = server_base_url.rstrip('/')
    return {
        metadata["name"]: f"{base_url}{metadata['endpoint_path']}"
        for metadata in TOOL_METADATA
    }


def validate_server_accessibility(server_base_url: str) -> Dict[str, Any]:
    """Validate that webhook server is accessible (basic connectivity check).

    Args:
        server_base_url: Base URL to validate

    Returns:
        Dictionary with validation results
    """
    import requests
    from urllib.parse import urlparse

    try:
        parsed = urlparse(server_base_url)
        if not parsed.scheme or not parsed.netloc:
            return {
                "accessible": False,
                "error": "Invalid URL format",
                "server_url": server_base_url
            }

        # Try to connect to base URL or health endpoint
        health_url = f"{server_base_url.rstrip('/')}/health"

        try:
            response = requests.get(health_url, timeout=10)
            return {
                "accessible": True,
                "status_code": response.status_code,
                "server_url": server_base_url,
                "health_endpoint": health_url
            }
        except requests.exceptions.RequestException:
            # Try base URL if health endpoint fails
            try:
                response = requests.get(server_base_url, timeout=10)
                return {
                    "accessible": True,
                    "status_code": response.status_code,
                    "server_url": server_base_url,
                    "note": "Health endpoint not available, but server responds"
                }
            except requests.exceptions.RequestException as e:
                return {
                    "accessible": False,
                    "error": str(e),
                    "server_url": server_base_url
                }

    except Exception as e:
        return {
            "accessible": False,
            "error": f"Validation error: {e}",
            "server_url": server_base_url
        }


# Module information for introspection
__module_info__ = {
    "generated_at": datetime.now().isoformat(),
    "tool_count": len(TOOL_METADATA),
    "functions": get_function_names(),
    "version": "1.0.0"
}

# For backward compatibility
def get_module_info() -> Dict[str, Any]:
    """Get information about this generated module.

    Returns:
        Dictionary with module metadata
    """
    return __module_info__.copy()


if __name__ == "__main__":
    # Example usage when module is run directly
    print(f"Generated tools module")
    print(f"Functions available: {len(TOOL_METADATA)}")
    for metadata in TOOL_METADATA:
        print(f"  - {metadata['name']}: {metadata['description']}")

    # Example of generating tools (requires server URL)
    import sys
    if len(sys.argv) > 1:
        server_url = sys.argv[1]
        print(f"\nGenerating tools with server URL: {server_url}")
        tools = generate_tools(server_url)
        print(f"Generated {len(tools)} CreateFunctionToolDto objects")

        # Show validation
        validation = validate_server_accessibility(server_url)
        print(f"Server accessibility: {validation}")
