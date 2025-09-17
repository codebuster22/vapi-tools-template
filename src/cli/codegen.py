"""Codegen CLI command implementation.

This module implements the 'codegen' command that generates Python code
with CreateFunctionToolDto objects from @vapi_function decorated functions.
"""

import sys
import json
import traceback
from typing import Optional

from .validation import ArgumentParser, ValidationError
from .output import print_codegen_success, print_error, print_function_summary, JsonFormatter, ProgressIndicator
from ..services.discovery import FunctionDiscoveryService
from ..services.code_generator import CodeGenerationEngine, CodeGenerationStats


def main() -> None:
    """Main entry point for codegen CLI command."""
    try:
        # Parse command line arguments
        parser = ArgumentParser.create_codegen_parser()
        args = parser.parse_args()

        # Validate arguments
        validated_args = ArgumentParser.validate_parsed_args(args, "codegen")

        # Run code generation
        exit_code = run_codegen(validated_args)
        sys.exit(exit_code)

    except KeyboardInterrupt:
        print_error("Code generation", "Operation cancelled by user")
        sys.exit(1)

    except Exception as e:
        print_error("Code generation", f"Unexpected error: {e}")
        if "--debug" in sys.argv:
            traceback.print_exc()
        sys.exit(1)


def run_codegen(validated_args: dict) -> int:
    """Run the code generation process.

    Args:
        validated_args: Validated command line arguments

    Returns:
        Exit code (0 for success, 1 for failure)
    """
    stats = CodeGenerationStats()
    stats.start()

    try:
        # Create a simple config for the code generator
        from pathlib import Path

        class SimpleConfig:
            def __init__(self, output_dir, scan_path):
                self.output_dir = Path(output_dir)
                self.scan_path = Path(scan_path)

        config = SimpleConfig(
            output_dir=validated_args["output_dir"],
            scan_path=validated_args["scan_path"]
        )

        # Initialize services
        discovery_service = FunctionDiscoveryService(config.scan_path)
        code_generator = CodeGenerationEngine(config)

        # Set up progress tracking
        progress = ProgressIndicator(4, "Code generation")

        # Step 1: Discover functions
        progress.step("Scanning for @vapi_function decorated functions...")
        discovered_functions = discovery_service.discover_vapi_functions()
        stats.functions_processed = len(discovered_functions)

        if not discovered_functions and not validated_args.get("json_output", False):
            print("No @vapi_function decorated functions found in scan path")

        # Step 2: Prepare function metadata
        progress.step("Processing function metadata...")
        function_metadata_list = []
        for func in discovered_functions:
            func_dict = func.to_dict()
            func_dict["parameter_count"] = len(func.parameters.get("properties", {}))
            function_metadata_list.append(func_dict)

        # Step 3: Generate code module
        progress.step("Generating Python module...")
        module_name = validated_args["module_name"]
        server_base_url = validated_args.get("server_url")

        output_file = code_generator.generate_tools_module(
            functions=discovered_functions,
            server_base_url=server_base_url,
            module_name=module_name
        )
        stats.files_generated = 1

        # Step 4: Validate generated code
        progress.step("Validating generated code...")
        validation_errors = code_generator.validate_generated_code(output_file)

        if validation_errors:
            for error in validation_errors:
                stats.add_error(error)

            if not validated_args.get("json_output", False):
                print_error("Code generation", f"Generated code validation failed")
                for error in validation_errors:
                    print(f"  • {error}")

            stats.finish()

            # Output JSON result if requested
            if validated_args.get("json_output", False):
                result = JsonFormatter.format_codegen_result(
                    success=False,
                    output_dir=str(validated_args["output_dir"]),
                    tool_count=len(discovered_functions),
                    module_name=module_name,
                    error="Code validation failed",
                    functions=function_metadata_list
                )
                print(json.dumps(result, indent=2))

            return 1

        # Success!
        stats.finish()
        progress.complete(f"Generated {len(discovered_functions)} tool definitions")

        # Output results
        if validated_args.get("json_output", False):
            # JSON output
            result = JsonFormatter.format_codegen_result(
                success=True,
                output_dir=str(validated_args["output_dir"]),
                tool_count=len(discovered_functions),
                module_name=module_name,
                functions=function_metadata_list
            )
            print(json.dumps(result, indent=2))
        else:
            # Human-readable output
            print_codegen_success(
                output_dir=validated_args["output_dir"],
                tool_count=len(discovered_functions),
                module_name=module_name
            )

            # Show function summary if functions were found
            if discovered_functions:
                print_function_summary(function_metadata_list)

        return 0

    except ValidationError as e:
        stats.add_error(str(e))
        stats.finish()

        if validated_args.get("json_output", False):
            result = JsonFormatter.format_codegen_result(
                success=False,
                output_dir=str(validated_args.get("output_dir", "")),
                tool_count=0,
                module_name=validated_args.get("module_name", ""),
                error=str(e)
            )
            print(json.dumps(result, indent=2))
        else:
            print_error("Code generation", str(e))

        return 1

    except Exception as e:
        stats.add_error(str(e))
        stats.finish()

        error_msg = str(e)
        if "permission" in error_msg.lower():
            error_msg = f"Permission denied. Check that output directory is writable: {e}"
        elif "not found" in error_msg.lower():
            error_msg = f"Required files not found. Check scan path and permissions: {e}"

        if validated_args.get("json_output", False):
            result = JsonFormatter.format_codegen_result(
                success=False,
                output_dir=str(validated_args.get("output_dir", "")),
                tool_count=0,
                module_name=validated_args.get("module_name", ""),
                error=error_msg
            )
            print(json.dumps(result, indent=2))
        else:
            print_error("Code generation", error_msg)

        return 1


def validate_codegen_environment() -> Optional[str]:
    """Validate environment for codegen operation.

    Returns:
        Error message if validation fails, None if successful
    """
    try:
        # Check Python version
        if sys.version_info < (3, 8):
            return "Python 3.8 or higher is required"

        # Check required imports
        try:
            import ast
            import inspect
            import importlib
        except ImportError as e:
            return f"Missing required Python modules: {e}"

        return None

    except Exception as e:
        return f"Environment validation error: {e}"


def show_codegen_help() -> None:
    """Show extended help for codegen command."""
    help_text = """
Codegen Command Help
===================

The 'codegen' command scans Python modules for functions decorated with @vapi_function
and generates Python code containing CreateFunctionToolDto objects ready for Vapi registration.

Usage Examples:
--------------

1. Basic usage (use defaults):
   uv run codegen

2. Custom output directory:
   uv run codegen --output-dir ./my_tools

3. Custom module name:
   uv run codegen --module-name my_vapi_tools

4. Specify server URL for webhooks:
   uv run codegen --server-url https://api.example.com

5. Scan specific directory:
   uv run codegen --scan-path ./my_functions

6. JSON output for automation:
   uv run codegen --json

Generated Output:
----------------

The command generates a Python module with:
- TOOL_METADATA: List of discovered function metadata
- generate_tools(): Function to create CreateFunctionToolDto objects
- register_tools(): Async function to register tools with Vapi
- get_tool_metadata(): Function to get metadata without registration

Function Discovery:
------------------

The command looks for Python functions decorated with @vapi_function:

    from src.services.vapi_schema import vapi_function

    @vapi_function(
        name="my_tool",
        description="Description for AI agent"
    )
    def my_function(param: str) -> dict:
        return {"result": param}

Common Issues:
-------------

1. "No functions found":
   - Check that scan path contains Python files
   - Verify functions use @vapi_function decorator
   - Ensure files can be imported (no syntax errors)

2. "Permission denied":
   - Check output directory is writable
   - Try using a different output directory

3. "Import errors":
   - Ensure scan path contains valid Python modules
   - Check that dependencies are installed

Environment Variables:
---------------------

SERVER_URL: Default server URL if not specified via --server-url

For more information, see the project documentation.
"""
    print(help_text)


if __name__ == "__main__":
    main()