# Research: Tool Code Generation and Registration

**Feature**: Tool Code Generation and Registration
**Date**: 2025-09-17
**Phase**: 0 - Research & Analysis

## Technical Decisions

### Vapi Server SDK Integration
**Decision**: Use vapi-server-sdk Python library (vapiai/server-sdk-python) for programmatic tool management
**Rationale**:
- Official Vapi SDK with comprehensive CreateFunctionToolDto support
- Async/sync client options align with FastAPI patterns
- Built-in error handling and request management
- Direct integration eliminates manual API calls

**Alternatives considered**:
- Manual HTTP requests to Vapi API - rejected due to complexity and lack of type safety
- Third-party wrapper libraries - rejected due to lack of official support

### CLI Framework Choice
**Decision**: Use Python's built-in argparse with entry points in pyproject.toml
**Rationale**:
- Native Python solution, no additional dependencies
- Integrates well with uv run command structure
- Supports environment-specific flag handling (--dev, --staging)
- FastAPI project already uses minimal dependency approach

**Alternatives considered**:
- Click framework - rejected to minimize dependencies per constitution
- Typer - rejected for same reason, despite nice features

### Code Generation Strategy
**Decision**: Function-based approach transforming @vapi_function metadata to CreateFunctionToolDto objects
**Rationale**:
- User specifically requested function-based approach over class-based
- Maintains existing decorator compatibility
- Generates executable Python modules for registration
- Separates generation from registration for flexible workflows

**Structure**:
```python
# Generated module structure
from vapi import Vapi, CreateFunctionToolDto
from vapi.types.open_ai_function import OpenAiFunction
from vapi.types.server import Server

def generate_tools() -> List[CreateFunctionToolDto]:
    return [
        CreateFunctionToolDto(
            function=OpenAiFunction(
                name="function_name",
                description="Function description",
                parameters={...}
            ),
            server=Server(url="webhook_url")
        )
    ]

async def register_tools(api_key: str, server_url: str) -> List[str]:
    client = Vapi(token=api_key)
    tool_ids = []
    for tool in generate_tools():
        result = client.tools.create(request=tool)
        tool_ids.append(result.id)
    return tool_ids
```

### Environment Management Patterns
**Decision**: Environment-specific configuration with server lifecycle management
**Rationale**:
- Development needs local server + localhost URLs
- Staging needs ngrok tunnel + public URLs
- Production uses external URLs from environment
- Each mode has distinct server lifecycle requirements

**Implementation approach**:
```python
class EnvironmentManager:
    async def setup_development(self) -> str:
        # Start local server, return localhost URL

    async def setup_staging(self) -> str:
        # Start server with ngrok, return public URL

    def setup_production(self) -> str:
        # Use environment URL, no server management
```

### Decorator Metadata Extraction
**Decision**: Introspection-based approach using function.__annotations__ and custom metadata storage
**Rationale**:
- Preserves existing @vapi_function decorator functionality
- Allows runtime discovery of decorated functions
- Supports parameter extraction from type hints
- Maintains backward compatibility with JSON schema export

**Pattern**:
```python
def extract_vapi_functions(module) -> List[VapiFunctionMetadata]:
    functions = []
    for name, obj in inspect.getmembers(module, inspect.isfunction):
        if hasattr(obj, '_vapi_metadata'):
            metadata = obj._vapi_metadata
            functions.append(VapiFunctionMetadata(
                name=metadata.get('name', name),
                description=metadata.get('description', obj.__doc__),
                parameters=extract_parameters(obj),
                server_url=metadata.get('server_url')
            ))
    return functions
```

## Dependencies Analysis

### Core Dependencies
- **vapi-server-sdk**: Tool registration and management
- **uvicorn**: Server management for dev/staging modes
- **ngrok**: Tunnel creation for staging environment
- **asyncio**: Async tool registration operations

### Existing Project Dependencies
- **FastAPI**: Webhook server (no changes needed)
- **Pydantic**: Request/response models (leverage for CLI validation)
- **pytest**: Testing framework (for generated code tests)

## Architecture Patterns

### Command Structure
```
uv run codegen
├── Scan for @vapi_function decorators
├── Extract metadata and parameters
├── Generate Python module with CreateFunctionToolDto objects
└── Output to configurable directory

uv run migrate [--dev|--staging]
├── Run codegen step
├── Setup environment-specific configuration
├── Start server if needed (dev/staging)
├── Register tools with Vapi platform
├── Maintain session or exit (based on environment)
└── Return tool IDs and status
```

### File Generation Pattern
```
generated/
├── tools.py              # Generated CreateFunctionToolDto objects
├── registration.py       # Registration logic
└── environment.py        # Environment management
```

### Error Handling Strategy
- Configuration validation before any operations
- Graceful degradation when Vapi API unavailable
- Clear error messages for missing environment variables
- Server startup failure recovery in dev/staging modes
- Tool registration conflict resolution

## Integration Points

### Existing Codebase Integration
- **src/services/functions.py**: Source of @vapi_function decorators
- **src/main.py**: Remove schema generation coupling
- **pyproject.toml**: Add CLI entry points
- **CLAUDE.md**: Update with new commands

### Backward Compatibility
- Maintain existing JSON schema export functionality
- Preserve all @vapi_function decorator features
- Keep webhook server operation unchanged
- Support gradual migration from manual to automated registration

## Performance Considerations

### Code Generation Performance
- Target: <1 second for dozens of functions
- Use caching for unchanged function metadata
- Minimize file I/O operations during generation

### Tool Registration Performance
- Target: <5 seconds for complete registration
- Batch operations where possible with Vapi SDK
- Async registration for parallel tool creation
- Retry logic for transient API failures

## Security Considerations

### API Key Management
- Environment variable priority: VAPI_API_KEY
- Command line argument support for CI/CD
- No storage of API keys in generated code
- Clear error messages for missing/invalid keys

### Server URL Configuration
- Development: localhost with configurable port
- Staging: ngrok with secure tunnel setup
- Production: HTTPS-only webhook URLs
- Validation of webhook URL accessibility

---

**Status**: Research complete - all technical unknowns resolved
**Next Phase**: Design & Contracts (data models, API contracts, quickstart)