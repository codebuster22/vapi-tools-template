"""Vapi function schema generation utilities.

This module provides decorators and utilities to automatically generate
Vapi-compatible function schemas from Python functions with type annotations
and docstrings.
"""

import inspect
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union, get_type_hints, get_origin, get_args
from functools import wraps
from dataclasses import dataclass
from enum import Enum
from docstring_parser import parse as parse_docstring


class VapiParameterType(Enum):
    """Supported Vapi parameter types."""
    STRING = "string"
    INTEGER = "integer"
    NUMBER = "number"
    BOOLEAN = "boolean"
    ARRAY = "array"
    OBJECT = "object"


@dataclass
class VapiParameter:
    """Represents a Vapi function parameter."""
    name: str
    param_type: VapiParameterType
    description: str
    required: bool = True
    enum_values: Optional[List[str]] = None
    items_type: Optional[VapiParameterType] = None
    properties: Optional[Dict[str, 'VapiParameter']] = None
    format: Optional[str] = None  # For date-time, email, etc.


@dataclass
class VapiFunction:
    """Represents a Vapi function definition."""
    name: str
    description: str
    parameters: List[VapiParameter]
    max_tokens: Optional[int] = None
    strict: bool = True
    async_execution: bool = False


def _python_type_to_vapi_type(python_type: type) -> VapiParameterType:
    """Convert Python type to Vapi parameter type."""
    type_mapping = {
        str: VapiParameterType.STRING,
        int: VapiParameterType.INTEGER,
        float: VapiParameterType.NUMBER,
        bool: VapiParameterType.BOOLEAN,
        list: VapiParameterType.ARRAY,
        dict: VapiParameterType.OBJECT,
    }

    # Handle Union types (Optional is Union[X, None])
    origin = get_origin(python_type)
    if origin is Union:
        args = get_args(python_type)
        # If it's Optional (Union with None), get the non-None type
        non_none_types = [arg for arg in args if arg is not type(None)]
        if non_none_types:
            python_type = non_none_types[0]
            return _python_type_to_vapi_type(python_type)

    # Handle List types
    if origin is list:
        return VapiParameterType.ARRAY

    # Handle Dict types
    if origin is dict:
        return VapiParameterType.OBJECT

    return type_mapping.get(python_type, VapiParameterType.STRING)


def _extract_parameter_info(
    func: callable,
    parameter_descriptions: Optional[Dict[str, str]] = None
) -> List[VapiParameter]:
    """Extract parameter information from function signature, annotations, and docstring.

    Args:
        func: The function to extract parameters from
        parameter_descriptions: Optional override descriptions for parameters

    Returns:
        List of VapiParameter objects
    """
    signature = inspect.signature(func)
    type_hints = get_type_hints(func)
    parameters = []

    # Parse docstring for parameter descriptions
    docstring = inspect.getdoc(func)
    parsed_doc = parse_docstring(docstring) if docstring else None

    # Build a map of parameter descriptions from docstring
    docstring_params = {}
    if parsed_doc and parsed_doc.params:
        for doc_param in parsed_doc.params:
            docstring_params[doc_param.arg_name] = doc_param.description

    for param_name, param in signature.parameters.items():
        if param_name == 'self' or param_name == 'cls':
            continue

        # Get type information
        param_type = type_hints.get(param_name, str)
        vapi_type = _python_type_to_vapi_type(param_type)

        # Check if parameter is required (no default value)
        required = param.default == inspect.Parameter.empty

        # Determine description with priority:
        # 1. Override from parameter_descriptions
        # 2. From docstring
        # 3. Default
        if parameter_descriptions and param_name in parameter_descriptions:
            description = parameter_descriptions[param_name]
        elif param_name in docstring_params:
            description = docstring_params[param_name]
        else:
            description = f"Parameter: {param_name}"

        # Handle special format types
        format_hint = None
        if param_type == str:
            # Check for common format patterns in description
            desc_lower = description.lower()
            if 'date' in desc_lower or 'datetime' in desc_lower or 'iso' in desc_lower:
                format_hint = "date-time"
            elif 'email' in desc_lower:
                format_hint = "email"
            elif 'url' in desc_lower or 'uri' in desc_lower:
                format_hint = "uri"

        parameters.append(VapiParameter(
            name=param_name,
            param_type=vapi_type,
            description=description,
            required=required,
            format=format_hint
        ))

    return parameters


def vapi_function(
    name: Optional[str] = None,
    description: Optional[str] = None,
    max_tokens: Optional[int] = None,
    strict: bool = True,
    async_execution: bool = False,
    parameter_descriptions: Optional[Dict[str, str]] = None
):
    """Decorator to mark a function for Vapi schema generation.

    The decorator extracts information from both the function signature and docstring,
    with optional overrides for specific Vapi requirements.

    Args:
        name: Function name for Vapi (defaults to Python function name)
        description: Function description for Vapi (defaults to docstring)
        max_tokens: Maximum tokens for function execution
        strict: Enable strict parameter validation
        async_execution: Whether function should execute asynchronously
        parameter_descriptions: Override descriptions for specific parameters

    Priority for descriptions:
        1. Decorator overrides (if provided)
        2. Function docstring
        3. Default generated text

    Example:
        @vapi_function()  # Will use docstring
        def update_appointment(
            calendar_id: str,
            event_id: str,
            summary: Optional[str] = None
        ) -> Dict[str, Any]:
            '''Update an existing appointment.

            Args:
                calendar_id: The calendar containing the appointment.
                event_id: The unique appointment identifier.
                summary: New title for the appointment.
            '''
            pass

        # Or with overrides for Vapi-specific instructions:
        @vapi_function(
            description="✏️ APPOINTMENT TOOL - Special AI instructions",
            parameter_descriptions={
                "calendar_id": "🔗 FROM get_events: Special Vapi context"
            }
        )
        def update_appointment(...):
            pass
    """
    def decorator(func):
        # Extract function information
        func_name = name or func.__name__

        # Get function description with priority:
        # 1. Override from decorator
        # 2. From docstring (everything before Args section)
        # 3. Default
        if description:
            func_description = description
        else:
            docstring = inspect.getdoc(func)
            if docstring:
                parsed_doc = parse_docstring(docstring)
                # Combine short and long description (everything before Args)
                parts = []

                if parsed_doc.short_description:
                    parts.append(parsed_doc.short_description)

                if parsed_doc.long_description:
                    # Long description contains everything after short description
                    # but before the Args section
                    parts.append(parsed_doc.long_description)

                if parts:
                    # Join with appropriate spacing, removing extra whitespace
                    func_description = '\n\n'.join(parts).strip()
                else:
                    # Fallback to raw docstring up to Args section
                    # Split by common section markers
                    for marker in ['\n\nArgs:', '\n\nArguments:', '\n\nParameters:', '\n\nParams:']:
                        if marker in docstring:
                            func_description = docstring.split(marker)[0].strip()
                            break
                    else:
                        # No Args section found, use full docstring
                        func_description = docstring.strip()
            else:
                func_description = f"Function: {func_name}"

        # Extract parameters with docstring support
        parameters = _extract_parameter_info(func, parameter_descriptions)

        # Create VapiFunction object (no server_url here!)
        vapi_func = VapiFunction(
            name=func_name,
            description=func_description,
            parameters=parameters,
            max_tokens=max_tokens,
            strict=strict,
            async_execution=async_execution
        )

        # Attach schema to function
        func._vapi_function = vapi_func

        @wraps(func)
        def wrapper(*args, **kwargs):
            return func(*args, **kwargs)

        return wrapper

    return decorator


def generate_vapi_schema(vapi_func: VapiFunction, server_url: str) -> Dict[str, Any]:
    """Generate Vapi-compatible schema from VapiFunction object.

    Args:
        vapi_func: VapiFunction object with function definition
        server_url: Webhook server URL (required)

    Returns:
        Dictionary containing Vapi-compatible function schema
    """
    # Build parameters object
    properties = {}
    required = []

    for param in vapi_func.parameters:
        param_schema = {
            "type": param.param_type.value,
            "description": param.description
        }

        # Add format if specified
        if param.format:
            param_schema["format"] = param.format

        # Add enum values if specified
        if param.enum_values:
            param_schema["enum"] = param.enum_values

        # Handle array type
        if param.param_type == VapiParameterType.ARRAY and param.items_type:
            param_schema["items"] = {"type": param.items_type.value}

        # Handle object type
        if param.param_type == VapiParameterType.OBJECT and param.properties:
            param_schema["properties"] = {
                prop_name: {
                    "type": prop.param_type.value,
                    "description": prop.description
                }
                for prop_name, prop in param.properties.items()
            }

        properties[param.name] = param_schema

        if param.required:
            required.append(param.name)

    # Build complete schema
    schema = {
        "type": "function",
        "function": {
            "name": vapi_func.name,
            "description": vapi_func.description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required
            }
        },
        "serverUrl": server_url  # Always required
    }

    # Add optional properties
    if vapi_func.max_tokens:
        schema["function"]["maxTokens"] = vapi_func.max_tokens

    if vapi_func.strict is not None:
        schema["function"]["strict"] = vapi_func.strict

    if vapi_func.async_execution:
        schema["async"] = vapi_func.async_execution

    return schema


def get_function_schema(func: callable, server_url: str) -> Optional[Dict[str, Any]]:
    """Get Vapi schema for a decorated function.

    Args:
        func: Function decorated with @vapi_function
        server_url: Webhook server URL (required)

    Returns:
        Vapi-compatible schema dict or None if function not decorated
    """
    if not hasattr(func, '_vapi_function'):
        return None

    return generate_vapi_schema(func._vapi_function, server_url)


def generate_schema_filename(prefix: str = "vapi_schemas") -> str:
    """Generate a timestamped filename for schema export.

    Args:
        prefix: Filename prefix (default: "vapi_schemas")

    Returns:
        Filename with timestamp like "vapi_schemas_20240115_143022.json"
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"{prefix}_{timestamp}.json"


def get_default_output_path(output_file: Optional[str] = None) -> Path:
    """Get the output path for schema files.

    Args:
        output_file: Optional custom output file path

    Returns:
        Path object for the output file
    """
    if output_file:
        # Use provided path as-is
        return Path(output_file)

    # Default to tool_schemas/ folder with auto-generated filename
    default_dir = Path("tool_schemas")
    default_dir.mkdir(exist_ok=True)

    filename = generate_schema_filename()
    return default_dir / filename


def export_functions_schema(
    functions: List[callable],
    server_url: str,
    output_file: Optional[str] = None,
    output_dir: Optional[str] = None
) -> tuple[List[Dict[str, Any]], Path]:
    """Export schemas for multiple functions.

    Args:
        functions: List of functions decorated with @vapi_function
        server_url: Webhook server URL (required)
        output_file: Optional specific file path (overrides output_dir)
        output_dir: Optional directory for output (default: "tool_schemas")

    Returns:
        Tuple of (list of Vapi-compatible schemas, Path to saved file)
    """
    schemas = []

    for func in functions:
        schema = get_function_schema(func, server_url)
        if schema:
            schemas.append(schema)

    # Determine output path
    if output_file:
        # Use explicit file path
        output_path = Path(output_file)
    else:
        # Use directory with auto-generated filename
        if output_dir:
            dir_path = Path(output_dir)
        else:
            dir_path = Path("tool_schemas")

        dir_path.mkdir(exist_ok=True, parents=True)
        filename = generate_schema_filename()
        output_path = dir_path / filename

    # Save to file
    output_path.parent.mkdir(exist_ok=True, parents=True)
    with open(output_path, 'w') as f:
        json.dump(schemas, f, indent=2, ensure_ascii=False)

    return schemas, output_path


# Example usage
if __name__ == "__main__":
    # Example 1: Using pure docstring
    @vapi_function()
    def get_weather(city: str, units: str = "fahrenheit") -> Dict[str, Any]:
        """Get current weather for a city.

        Args:
            city: City name for weather lookup.
            units: Temperature units (celsius or fahrenheit).

        Returns:
            Weather data with temperature and conditions.
        """
        return {"city": city, "temperature": 72}

    # Example 2: With overrides for Vapi
    @vapi_function(
        description="✏️ APPOINTMENT MODIFICATION TOOL - Use when customers need to change existing appointments",
        parameter_descriptions={
            "calendar_id": "🔗 FROM get_events: Use 'organizer.email' or exact calendar_id where appointment exists",
            "event_id": "🔗 FROM get_events: Use exact 'id' field from appointment to modify"
        }
    )
    def update_appointment(
        calendar_id: str,
        event_id: str,
        summary: Optional[str] = None,
        start_time: Optional[str] = None
    ) -> Dict[str, Any]:
        """Update an existing appointment.

        Args:
            calendar_id: Calendar containing the appointment.
            event_id: Unique appointment identifier.
            summary: New title for the appointment.
            start_time: New start time in ISO format.
        """
        return {"status": "updated"}

    # Generate schemas with explicit server URL
    print("Example 1 - Pure Docstring:")
    schema1 = get_function_schema(get_weather, "https://your-server.com/webhook/vapi")
    print(json.dumps(schema1, indent=2))

    print("\nExample 2 - With Overrides:")
    schema2 = get_function_schema(update_appointment, "https://your-server.com/webhook/vapi")
    print(json.dumps(schema2, indent=2))