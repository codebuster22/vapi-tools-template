# Quickstart: Vapi Webhook Server

## Overview
Quick start guide for running and testing the Vapi webhook server.

## Prerequisites
- Python 3.13+
- pip package manager

## Installation

1. **Clone and setup project**:
```bash
git checkout 001-initial-server-that
cd auto-agent
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

2. **Install dependencies**:
```bash
pip install -e .
# Dependencies: fastapi, pydantic, uvicorn, pytest, httpx
```

## Running the Server

### Development Mode
```bash
# Start the development server
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000

# Server will start at: http://localhost:8000
# API docs available at: http://localhost:8000/docs
```

### Production Mode
```bash
# Start production server
uvicorn src.main:app --host 0.0.0.0 --port 8000 --workers 1
```

## Testing the API

### Health Check
```bash
curl -X GET http://localhost:8000/health
# Expected response:
# {"status": "healthy", "timestamp": "2025-01-17T10:30:00Z"}
```

### Webhook Endpoints

#### Test Sync Function
```bash
curl -X POST http://localhost:8000/webhook/vapi \
  -H "Content-Type: application/json" \
  -d '{
    "message": {
      "type": "tool-calls",
      "toolCallList": [
        {
          "id": "test_call_1",
          "name": "sync_dummy_function",
          "arguments": {}
        }
      ]
    }
  }'

# Expected response:
# {
#   "results": [
#     {
#       "toolCallId": "test_call_1",
#       "result": "Request received, called function: sync_dummy_function"
#     }
#   ]
# }
```

#### Test Async Function
```bash
curl -X POST http://localhost:8000/webhook/vapi \
  -H "Content-Type: application/json" \
  -d '{
    "message": {
      "type": "tool-calls",
      "toolCallList": [
        {
          "id": "test_call_2",
          "name": "async_dummy_function_1",
          "arguments": {"param": "test"}
        }
      ]
    }
  }'

# Expected response:
# {
#   "results": [
#     {
#       "toolCallId": "test_call_2",
#       "result": "Request received, called function: async_dummy_function_1"
#     }
#   ]
# }
```

#### Test Error Handling
```bash
curl -X POST http://localhost:8000/webhook/vapi \
  -H "Content-Type: application/json" \
  -d '{
    "message": {
      "type": "tool-calls",
      "toolCallList": [
        {
          "id": "test_call_3",
          "name": "nonexistent_function",
          "arguments": {}
        }
      ]
    }
  }'

# Expected response:
# {
#   "results": [
#     {
#       "toolCallId": "test_call_3",
#       "error": "Function 'nonexistent_function' not found"
#     }
#   ]
# }
```

#### Test Multiple Function Calls
```bash
curl -X POST http://localhost:8000/webhook/vapi \
  -H "Content-Type: application/json" \
  -d '{
    "message": {
      "type": "tool-calls",
      "toolCallList": [
        {
          "id": "call_1",
          "name": "sync_dummy_function",
          "arguments": {}
        },
        {
          "id": "call_2",
          "name": "async_dummy_function_2",
          "arguments": {}
        }
      ]
    }
  }'

# Expected response:
# {
#   "results": [
#     {
#       "toolCallId": "call_1",
#       "result": "Request received, called function: sync_dummy_function"
#     },
#     {
#       "toolCallId": "call_2",
#       "result": "Request received, called function: async_dummy_function_2"
#     }
#   ]
# }
```

## Running Tests

### All Tests
```bash
pytest tests/ -v
```

### Contract Tests Only
```bash
pytest tests/contract/ -v
```

### Integration Tests Only
```bash
pytest tests/integration/ -v
```

### Unit Tests Only
```bash
pytest tests/unit/ -v
```

## API Documentation

### Interactive Docs
Visit http://localhost:8000/docs for Swagger UI interface

### OpenAPI Schema
Visit http://localhost:8000/openapi.json for raw OpenAPI schema

## Available Functions

The server includes three dummy functions for testing:

1. **sync_dummy_function** (synchronous)
   - Returns: "sync_dummy_function"
   - Arguments: any dict (ignored)

2. **async_dummy_function_1** (asynchronous)
   - Returns: "async_dummy_function_1"
   - Arguments: any dict (ignored)

3. **async_dummy_function_2** (asynchronous)
   - Returns: "async_dummy_function_2"
   - Arguments: any dict (ignored)

## Configuration

### Environment Variables
- `HOST`: Server host (default: 0.0.0.0)
- `PORT`: Server port (default: 8000)
- `LOG_LEVEL`: Logging level (default: INFO)

### Example .env file
```bash
HOST=0.0.0.0
PORT=8000
LOG_LEVEL=INFO
```

## Troubleshooting

### Common Issues

#### Port Already in Use
```bash
# Find and kill process using port 8000
lsof -ti:8000 | xargs kill -9
```

#### Import Errors
```bash
# Ensure you're in the project root and venv is activated
source .venv/bin/activate
pip install -e .
```

#### Function Not Found
- Check function name spelling in request
- Verify function is registered in the function registry
- Check server logs for detailed error messages

### Logs
Server logs are output to stdout in JSON format for easy parsing.

## Next Steps
1. Integrate with Vapi by configuring the webhook URL
2. Add custom functions by extending the function registry
3. Add authentication if required
4. Configure production deployment (Docker, etc.)