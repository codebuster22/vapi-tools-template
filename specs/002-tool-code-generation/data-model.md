# Data Model: Tool Code Generation and Registration

**Feature**: Tool Code Generation and Registration
**Date**: 2025-09-17
**Phase**: 1 - Design & Contracts

## Core Entities

### VapiFunctionMetadata
Represents metadata extracted from @vapi_function decorated functions.

**Fields**:
- `name: str` - Function name for tool registration
- `description: str` - Human-readable description for AI agent
- `parameters: Dict[str, Any]` - OpenAI function parameter schema
- `server_url: Optional[str]` - Override webhook URL for this function
- `original_function: Callable` - Reference to decorated function
- `module_path: str` - Module path where function is defined

**Validation Rules**:
- Name must be valid Python identifier
- Description required and non-empty
- Parameters must follow OpenAI function schema format
- Server URL must be valid HTTP/HTTPS URL if provided

### EnvironmentConfig
Configuration for environment-specific deployment modes.

**Fields**:
- `mode: EnvironmentMode` - Development, staging, or production
- `api_key: str` - Vapi platform API key
- `server_url: Optional[str]` - Base server URL for webhooks
- `port: int` - Server port (dev/staging modes)
- `ngrok_token: Optional[str]` - Ngrok authentication token (staging)
- `output_dir: Path` - Directory for generated code

**Validation Rules**:
- API key required and non-empty
- Port must be between 1024-65535
- Output directory must be writable
- Ngrok token required for staging mode

**State Transitions**:
```
PENDING → CONFIGURED → ACTIVE → TERMINATED
    ↓         ↓          ↓         ↓
  validate  setup    register   cleanup
```

### GeneratedTool
Represents a generated CreateFunctionToolDto ready for registration.

**Fields**:
- `function_name: str` - Tool function name
- `dto_object: CreateFunctionToolDto` - Vapi SDK DTO object
- `webhook_endpoint: str` - Complete webhook URL
- `registration_id: Optional[str]` - Vapi platform tool ID after registration

**Relationships**:
- Generated from: VapiFunctionMetadata
- Registered via: EnvironmentConfig
- Produces: RegistrationResult

### RegistrationResult
Result of tool registration operation.

**Fields**:
- `tool_id: str` - Vapi platform assigned tool ID
- `function_name: str` - Associated function name
- `status: RegistrationStatus` - Success, failed, or pending
- `error_message: Optional[str]` - Error details if failed
- `registered_at: datetime` - Registration timestamp

**Validation Rules**:
- Tool ID format matches Vapi platform UUID format
- Status transitions: pending → success/failed
- Error message required when status is failed

## Enumerations

### EnvironmentMode
```python
class EnvironmentMode(Enum):
    DEVELOPMENT = "development"  # Local server + localhost URLs
    STAGING = "staging"          # Server + ngrok tunnel + public URLs
    PRODUCTION = "production"    # External URLs from environment
```

### RegistrationStatus
```python
class RegistrationStatus(Enum):
    PENDING = "pending"     # Registration not yet attempted
    SUCCESS = "success"     # Successfully registered with Vapi
    FAILED = "failed"       # Registration failed with error
```

## Entity Relationships

```
VapiFunctionMetadata (1) → (1) GeneratedTool
    ↓
    generates
    ↓
CreateFunctionToolDto → (via EnvironmentConfig) → RegistrationResult
```

## Data Flow

### Code Generation Flow
```
1. Scan modules for @vapi_function decorators
2. Extract VapiFunctionMetadata from each decorated function
3. Transform metadata into GeneratedTool with CreateFunctionToolDto
4. Output Python module with generation functions
```

### Registration Flow
```
1. Load EnvironmentConfig from CLI arguments/environment
2. Setup environment (start server, configure URLs)
3. Load GeneratedTool objects from generated module
4. Register each tool with Vapi platform
5. Collect RegistrationResult for each operation
6. Maintain session or cleanup based on environment mode
```

## Schema Definitions

### OpenAI Function Parameter Schema
```python
ParameterSchema = {
    "type": "object",
    "properties": {
        "param_name": {
            "type": "string|number|boolean|array|object",
            "description": "Parameter description",
            "enum": [...],           # Optional enum values
            "minimum": 0,            # For numbers
            "maximum": 100,          # For numbers
            "pattern": "regex",      # For strings
            "items": {...}           # For arrays
        }
    },
    "required": ["param_name"]
}
```

### CLI Configuration Schema
```python
CLIConfig = {
    "command": "codegen|migrate",
    "environment": "development|staging|production",
    "api_key": "string",
    "server_url": "url",
    "port": "integer",
    "output_dir": "path",
    "ngrok_token": "string"
}
```

## Validation Rules Summary

### Function Metadata Validation
- Function name must be unique within module
- Parameters must be valid OpenAI function schema
- Description must be present and informative
- Type hints must be extractable for parameter generation

### Environment Validation
- API key must be valid Vapi platform token
- Server URLs must be accessible HTTP/HTTPS endpoints
- Ngrok token must be valid for staging mode
- Output directory must exist and be writable

### Registration Validation
- All generated tools must have unique names
- Webhook URLs must be accessible during registration
- Tool registration must return valid Vapi platform IDs
- Failed registrations must provide meaningful error messages

---

**Status**: Data model complete with entities, relationships, and validation rules
**Next**: Generate API contracts and test scenarios