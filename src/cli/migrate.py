"""Migrate CLI command implementation.

This module implements the 'migrate' command that generates code and registers
tools with environment-specific deployment (development, staging, production).
"""

import sys
import json
import asyncio
import traceback
import os
import logging
from typing import Optional, List, Dict, Any
from pathlib import Path

from .validation import ArgumentParser, ValidationError, get_env_with_validation
from .output import (
    print_migrate_success, print_migrate_partial_success, print_error,
    print_function_summary, print_registration_summary,
    JsonFormatter, ProgressIndicator
)
from ..services.discovery import FunctionDiscoveryService
from ..services.code_generator import CodeGenerationEngine

logger = logging.getLogger(__name__)


def main() -> None:
    """Main entry point for migrate CLI command."""
    try:
        # Parse command line arguments
        parser = ArgumentParser.create_migrate_parser()
        args = parser.parse_args()

        # Validate arguments
        validated_args = ArgumentParser.validate_parsed_args(args, "migrate")

        # Run migration
        exit_code = asyncio.run(run_migrate(validated_args))
        sys.exit(exit_code)

    except KeyboardInterrupt:
        print_error("Tool migration", "Operation cancelled by user")
        sys.exit(1)

    except Exception as e:
        print_error("Tool migration", f"Unexpected error: {e}")
        if "--debug" in sys.argv:
            traceback.print_exc()
        sys.exit(1)


async def run_migrate(validated_args: dict) -> int:
    """Run the tool migration process.

    Args:
        validated_args: Validated command line arguments

    Returns:
        Exit code (0 for success, 1 for failure)
    """
    try:
        server_url = validated_args["server_url"]
        api_key = validated_args["api_key"]

        # Initialize services
        discovery_service = FunctionDiscoveryService(validated_args["scan_path"])
        
        # Set up progress tracking
        progress = ProgressIndicator(4, "Tool migration")

        # Step 1: Discover functions
        progress.step("Discovering @vapi_function decorated functions...")
        discovered_functions = discovery_service.discover_vapi_functions()

        if not discovered_functions:
            message = "No @vapi_function decorated functions found"
            if validated_args.get("json_output", False):
                result = JsonFormatter.format_migrate_result(
                    success=True,
                    environment="production",
                    server_url=server_url,
                    registration_results=[],
                    error=message
                )
                print(json.dumps(result, indent=2))
            else:
                print(f"ℹ️  {message}")
            return 0

        # Step 2: Generate code module
        progress.step("Generating Python module with tool definitions...")
        
        # Create a simple config for the code generator
        from pathlib import Path
        
        class SimpleConfig:
            def __init__(self, output_dir):
                self.output_dir = Path(output_dir)
        
        config = SimpleConfig(validated_args["output_dir"])
        code_generator = CodeGenerationEngine(config)

        output_file = code_generator.generate_tools_module(
            functions=discovered_functions,
            server_base_url=server_url,
            module_name="generated_tools"
        )

        # Step 3: Load and prepare tools for registration
        progress.step("Preparing tools for registration...")
        try:
            # Import the generated module
            import importlib.util
            spec = importlib.util.spec_from_file_location("generated_tools", output_file)
            generated_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(generated_module)

            # Generate tools for registration
            tools = generated_module.generate_tools(server_url)

        except Exception as e:
            error_msg = f"Failed to load generated module: {e}"
            if validated_args.get("json_output", False):
                result = JsonFormatter.format_migrate_result(
                    success=False,
                    environment="production",
                    server_url=server_url,
                    registration_results=[],
                    error=error_msg
                )
                print(json.dumps(result, indent=2))
            else:
                print_error("Tool migration", error_msg)
            return 1

        # Step 4: Register tools with Vapi platform
        progress.step(f"Registering {len(tools)} tools with Vapi platform...")
        registration_results = await generated_module.register_tools(
            api_key=api_key,
            server_base_url=server_url,
            timeout=validated_args["timeout"]
        )

        # Analyze results
        successful_results = [r for r in registration_results if r.get("status") == "success"]
        failed_results = [r for r in registration_results if r.get("status") == "failed"]

        success_count = len(successful_results)
        failed_count = len(failed_results)
        tool_ids = [r.get("tool_id") for r in successful_results if r.get("tool_id")]

        # Determine overall success
        overall_success = failed_count == 0 and success_count > 0

        # Complete progress
        if overall_success:
            progress.complete(f"Successfully registered {success_count} tools")
        elif success_count > 0:
            progress.complete(f"Partially completed: {success_count} success, {failed_count} failed")
        else:
            progress.complete("Registration completed with errors")

        # Output results
        if validated_args.get("json_output", False):
            # JSON output
            result = JsonFormatter.format_migrate_result(
                success=overall_success,
                environment="production",
                server_url=server_url,
                registration_results=registration_results
            )
            print(json.dumps(result, indent=2))
        else:
            # Human-readable output
            if overall_success:
                print_migrate_success(
                    environment="production",
                    registered_count=success_count,
                    server_url=server_url,
                    tool_ids=tool_ids
                )
            elif success_count > 0:
                print_migrate_partial_success(
                    environment="production",
                    success_count=success_count,
                    failed_count=failed_count,
                    registration_results=registration_results
                )
            else:
                print_error("Tool migration", "All tool registrations failed")

            # Show detailed results
            print_registration_summary(registration_results)

        return 0 if overall_success else 1

    except ValidationError as e:
        if validated_args.get("json_output", False):
            result = JsonFormatter.format_migrate_result(
                success=False,
                environment="production",
                server_url=validated_args.get("server_url", ""),
                registration_results=[],
                error=str(e)
            )
            print(json.dumps(result, indent=2))
        else:
            print_error("Tool migration", str(e))
        return 1

    except Exception as e:
        error_msg = str(e)
        if "api" in error_msg.lower() and "key" in error_msg.lower():
            error_msg = f"API authentication failed. Check your API key: {e}"
        elif "connection" in error_msg.lower():
            error_msg = f"Network connection failed. Check internet connectivity: {e}"

        if validated_args.get("json_output", False):
            result = JsonFormatter.format_migrate_result(
                success=False,
                environment="production",
                server_url=validated_args.get("server_url", ""),
                registration_results=[],
                error=error_msg
            )
            print(json.dumps(result, indent=2))
        else:
            print_error("Tool migration", error_msg)
        return 1




if __name__ == "__main__":
    main()