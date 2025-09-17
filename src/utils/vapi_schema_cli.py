#!/usr/bin/env python3
"""CLI utility for generating Vapi function schemas."""

import argparse
import sys
import json
from pathlib import Path
from typing import List, Dict, Any

# Add src to path
sys.path.append(str(Path(__file__).parent.parent))

from services.functions import function_registry


def load_functions_from_module(module_path: str) -> None:
    """Load functions from a Python module into the registry.

    Args:
        module_path: Path to Python module containing decorated functions
    """
    import importlib.util

    spec = importlib.util.spec_from_file_location("functions_module", module_path)
    if spec is None or spec.loader is None:
        raise ValueError(f"Could not load module from {module_path}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    # Auto-register functions with @vapi_function decorator
    for name in dir(module):
        obj = getattr(module, name)
        if callable(obj) and hasattr(obj, '_vapi_function'):
            function_registry.register(name, obj)
            print(f"Registered function: {name}")


def export_schemas(
    server_url: str,
    output_file: str = None,
    output_dir: str = None,
    pretty: bool = True
) -> tuple[List[Dict[str, Any]], str]:
    """Export Vapi schemas for all registered functions.

    Args:
        server_url: Webhook server URL (required)
        output_file: Specific output file path (optional, overrides output_dir)
        output_dir: Output directory (optional, default: "tool_schemas")
        pretty: Whether to format JSON nicely

    Returns:
        Tuple of (list of schemas, path to saved file)
    """
    if not server_url:
        raise ValueError("server_url is required for schema generation")

    # Use the function registry's export method which handles file saving
    schemas, saved_path = function_registry.export_vapi_schemas(
        server_url=server_url,
        output_file=output_file,
        output_dir=output_dir
    )

    if not schemas:
        print("No functions with @vapi_function decorator found!")
        return schemas, None

    print(f"Exported {len(schemas)} schemas to {saved_path}")
    return schemas, saved_path


def list_functions() -> None:
    """List all registered functions and their info."""
    func_info = function_registry.get_function_info()

    if not func_info:
        print("No functions registered!")
        return

    print(f"Registered Functions ({len(func_info)}):")
    print("=" * 50)

    for name, info in func_info.items():
        print(f"\n{name}:")
        print(f"  Type: {'Async' if info['is_async'] else 'Sync'}")
        print(f"  Has Vapi Schema: {info['has_vapi_schema']}")

        if info['has_vapi_schema']:
            vapi_info = info['vapi_info']
            print(f"  Vapi Name: {vapi_info['name']}")
            print(f"  Description: {vapi_info['description'][:100]}...")
            print(f"  Parameters: {vapi_info['parameter_count']}")
            print(f"  Required: {vapi_info['required_params']}")

        print(f"  Signature: {info['signature']}")


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Generate Vapi function schemas from decorated Python functions",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Generate schemas with auto-generated filename in tool_schemas/ folder
  python vapi_schema_cli.py --module examples/my_functions.py --server-url https://my-server.com/webhook/vapi

  # Specify custom output directory
  python vapi_schema_cli.py --module examples/my_functions.py --server-url https://my-server.com/webhook/vapi --output-dir schemas

  # Specify exact output file path
  python vapi_schema_cli.py --module examples/my_functions.py --server-url https://my-server.com/webhook/vapi --output my_schemas.json

  # List registered functions (no schemas generated)
  python vapi_schema_cli.py --module examples/my_functions.py --list-functions

  # Generate compact JSON in custom directory
  python vapi_schema_cli.py --module examples/my_functions.py --server-url https://my-server.com/webhook/vapi --output-dir prod_schemas --compact

Output Behavior:
  - Default: Saves to 'tool_schemas/vapi_schemas_YYYYMMDD_HHMMSS.json'
  - With --output-dir: Saves to 'custom_dir/vapi_schemas_YYYYMMDD_HHMMSS.json'
  - With --output: Saves to exact specified path
        """
    )

    parser.add_argument(
        "--module", "-m",
        help="Path to Python module containing functions with @vapi_function decorator"
    )

    parser.add_argument(
        "--server-url", "-s",
        required=False,  # Not required when using --list-functions
        help="Webhook server URL (e.g., https://your-server.com/webhook/vapi). Required for schema generation."
    )

    parser.add_argument(
        "--output", "-o",
        help="Specific output file path (overrides --output-dir)"
    )

    parser.add_argument(
        "--output-dir", "-d",
        help="Output directory for schemas (default: 'tool_schemas' with auto-generated filename)"
    )

    parser.add_argument(
        "--list-functions", "-l",
        action="store_true",
        help="List all registered functions and their information"
    )

    parser.add_argument(
        "--compact",
        action="store_true",
        help="Output compact JSON (no indentation)"
    )

    args = parser.parse_args()

    # Load functions from module if specified
    if args.module:
        try:
            load_functions_from_module(args.module)
        except Exception as e:
            print(f"Error loading module {args.module}: {e}")
            sys.exit(1)

    # List functions if requested
    if args.list_functions:
        list_functions()
        return

    # Generate schemas if not just listing
    if not args.list_functions:
        if not args.server_url:
            print("Error: --server-url is required for schema generation")
            print("\nUsage:")
            print("  python vapi_schema_cli.py --module my_functions.py --server-url https://your-server.com/webhook/vapi")
            print("\nTo just list functions without generating schemas:")
            print("  python vapi_schema_cli.py --module my_functions.py --list-functions")
            sys.exit(1)

        try:
            schemas, saved_path = export_schemas(
                server_url=args.server_url,
                output_file=args.output,
                output_dir=args.output_dir,
                pretty=not args.compact
            )

            if schemas:
                print(f"\n✅ Successfully generated {len(schemas)} Vapi function schemas!")
                print(f"📄 Schemas saved to: {saved_path}")
                print("\n🔗 Next steps:")
                print("1. Upload these schemas to your Vapi dashboard")
                print("2. Configure your assistant to use these functions")
                print("3. Test the functions with your webhook endpoint")

        except Exception as e:
            print(f"Error generating schemas: {e}")
            sys.exit(1)


if __name__ == "__main__":
    main()