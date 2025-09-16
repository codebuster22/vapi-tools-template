# Data Model: Vapi Webhook Server

## Overview
Data structures and entities for the Vapi webhook server implementation.

## Core Entities

### 1. ToolCall
Represents an individual function call from Vapi.

**Fields**:
- `id: str` - Unique identifier for the tool call (required)
- `name: str` - Name of the function to execute (required)
- `arguments: dict` - Parameters to pass to the function (optional, default empty)

**Validation Rules**:
- `id` must be non-empty string
- `name` must be non-empty string matching registered function names
- `arguments` must be valid JSON object

**State Transitions**: N/A (immutable request data)

### 2. VapiMessage
Container for Vapi's message structure.

**Fields**:
- `type: str` - Message type, always "tool-calls" (default)
- `toolCallList: list[ToolCall]` - List of tool calls to execute (required)

**Validation Rules**:
- `toolCallList` must contain at least one ToolCall
- All ToolCall objects must be valid

**Relationships**:
- Contains multiple ToolCall entities

### 3. VapiWebhookRequest
Top-level request structure from Vapi.

**Fields**:
- `message: VapiMessage` - The message containing tool calls (required)

**Validation Rules**:
- `message` must be valid VapiMessage object

**Relationships**:
- Contains one VapiMessage entity

### 4. ToolResult
Result of executing a single function call.

**Fields**:
- `toolCallId: str` - ID matching the original ToolCall (required)
- `result: str | None` - Success result as string (optional)
- `error: str | None` - Error message if execution failed (optional)

**Validation Rules**:
- `toolCallId` must match a ToolCall.id from the request
- Exactly one of `result` or `error` must be set (not both, not neither)
- Both `result` and `error` must be single-line strings

**State Transitions**:
- Initial: Neither result nor error set
- Success: result set, error remains None
- Error: error set, result remains None

### 5. VapiWebhookResponse
Response structure sent back to Vapi.

**Fields**:
- `results: list[ToolResult]` - List of function execution results (required)

**Validation Rules**:
- `results` must contain exactly one ToolResult per ToolCall in request
- All ToolResult objects must be valid
- ToolResult.toolCallId values must match request ToolCall.id values

**Relationships**:
- Contains multiple ToolResult entities

### 6. FunctionRegistry
Internal registry for managing available functions.

**Fields**:
- `functions: dict[str, callable]` - Map of function name to callable (internal)

**Operations**:
- `register(name: str, func: callable)` - Add function to registry
- `get(name: str) -> callable | None` - Retrieve function by name
- `execute(name: str, arguments: dict) -> str` - Execute function with args

**Validation Rules**:
- Function names must be unique
- All functions must accept `arguments: dict` parameter
- All functions must return string or be async and return awaitable string

## Data Flow

```
1. Vapi Request → VapiWebhookRequest
2. VapiWebhookRequest.message → VapiMessage
3. VapiMessage.toolCallList → list[ToolCall]
4. For each ToolCall:
   a. Look up function in FunctionRegistry
   b. Execute function with ToolCall.arguments
   c. Create ToolResult with ToolCall.id and result/error
5. Collect all ToolResult → VapiWebhookResponse.results
6. Return VapiWebhookResponse to Vapi
```

## Example Data

### Request Example
```json
{
  "message": {
    "type": "tool-calls",
    "toolCallList": [
      {
        "id": "call_123",
        "name": "sync_dummy_function",
        "arguments": {"param1": "value1"}
      }
    ]
  }
}
```

### Response Example (Success)
```json
{
  "results": [
    {
      "toolCallId": "call_123",
      "result": "Request received, called function: sync_dummy_function"
    }
  ]
}
```

### Response Example (Error)
```json
{
  "results": [
    {
      "toolCallId": "call_123",
      "error": "Function 'unknown_function' not found"
    }
  ]
}
```

## Database Schema
N/A - This is a stateless service with no persistent storage requirements.

## Caching Strategy
N/A - No caching required for initial implementation.

## Performance Considerations
- All data structures are lightweight and fast to serialize/deserialize
- Function registry uses dictionary for O(1) lookup
- No complex relationships or queries needed
- Memory usage minimal for expected request sizes