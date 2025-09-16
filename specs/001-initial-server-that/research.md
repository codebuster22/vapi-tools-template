# Research: Vapi Webhook Server Implementation

## Overview
Research findings for implementing a FastAPI webhook server to handle Vapi custom tool calls.

## Key Decisions

### 1. Vapi Request/Response Format
**Decision**: Use Vapi's standard webhook format with `toolCallList` array and `results` response
**Rationale**:
- Vapi sends requests with `message.toolCallList` containing tool calls
- Each tool call has `id`, `name`, and `arguments`
- Response must include matching `toolCallId` for correlation
- Always return HTTP 200, with errors in response body
**Alternatives considered**:
- Custom response formats - rejected as incompatible with Vapi
- Different status codes for errors - rejected per Vapi requirements

### 2. FastAPI Webhook Pattern
**Decision**: Single POST endpoint at `/webhook/vapi` with Pydantic models
**Rationale**:
- FastAPI provides automatic request/response validation
- Pydantic models ensure type safety and generate OpenAPI docs
- Single endpoint simplifies routing and testing
- Async endpoint handler for performance
**Alternatives considered**:
- Multiple endpoints per function - rejected as overly complex
- Raw dict handling - rejected for lack of validation

### 3. Async Function Handling
**Decision**: Mixed sync/async functions with dynamic execution based on type
**Rationale**:
- Use `inspect.iscoroutinefunction()` to detect async functions
- Execute async functions with `await`
- Execute sync functions directly
- Allows flexible function registration
**Alternatives considered**:
- All async functions - rejected as requirement specifies mixed types
- Separate registries - rejected as unnecessarily complex

### 4. Function Registry Pattern
**Decision**: Dictionary-based registry with function name as key
**Rationale**:
- Simple O(1) lookup by function name
- Easy to extend with new functions
- Clear separation between registry and execution logic
**Alternatives considered**:
- Class-based registry - rejected as overkill for 3 functions
- Decorator pattern - considered but deferred for simplicity

### 5. Error Handling Strategy
**Decision**: Try-catch with structured error responses
**Rationale**:
- Catch all exceptions to prevent server crashes
- Return error in Vapi format: `{"error": "message"}`
- Log full exception for debugging
- Always return HTTP 200 per Vapi requirements
**Alternatives considered**:
- Let exceptions propagate - rejected as would crash server
- Custom exception classes - deferred for initial implementation

### 6. Logging Approach
**Decision**: Python's standard logging with JSON formatting
**Rationale**:
- Built-in Python logging is sufficient
- JSON format for structured logs
- Log at INFO level for requests, ERROR for exceptions
- Include request ID for tracing
**Alternatives considered**:
- Third-party loggers (loguru) - rejected as unnecessary dependency
- Plain print statements - rejected as unprofessional

## Best Practices Applied

### FastAPI Best Practices
1. **Pydantic Models**: Define clear request/response schemas
2. **Async Handlers**: Use async def for endpoint handlers
3. **Dependency Injection**: Use for shared resources (future)
4. **Exception Handlers**: Global handlers for consistency
5. **CORS Middleware**: Configure for frontend access
6. **Health Check**: Standard `/health` endpoint

### Testing Best Practices
1. **Contract Tests**: Validate API contracts first
2. **TestClient**: Use FastAPI's TestClient for integration tests
3. **Async Tests**: Use pytest-asyncio for async function tests
4. **Fixtures**: Shared test data and clients
5. **Mocking**: Mock external dependencies (if any)

### Project Structure Best Practices
1. **Separation of Concerns**: Models, services, API layers
2. **Single Responsibility**: Each module has one purpose
3. **Dependency Direction**: API → Services → Models
4. **Test Organization**: Mirror source structure

## Technical Specifications

### Request Schema
```python
class ToolCall(BaseModel):
    id: str
    name: str
    arguments: dict = {}

class VapiMessage(BaseModel):
    type: str = "tool-calls"
    toolCallList: list[ToolCall]

class VapiWebhookRequest(BaseModel):
    message: VapiMessage
```

### Response Schema
```python
class ToolResult(BaseModel):
    toolCallId: str
    result: str | None = None
    error: str | None = None

class VapiWebhookResponse(BaseModel):
    results: list[ToolResult]
```

### Function Signature
```python
# Sync function
def sync_function(arguments: dict) -> str:
    return "function_name"

# Async function
async def async_function(arguments: dict) -> str:
    return "function_name"
```

## Implementation Notes

1. **No Authentication**: Initial version has no auth per requirements
2. **No Rate Limiting**: Not required for initial implementation
3. **Single Request**: Handle one concurrent request initially
4. **Stateless**: No database or persistent storage needed
5. **Performance Target**: Sub-1 second response time achievable

## References
- Vapi Documentation: Custom tools webhook format
- FastAPI Documentation: Webhook implementation patterns
- Python asyncio: Mixed sync/async execution patterns