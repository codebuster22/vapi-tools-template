# Quickstart: Tool Code Generation and Registration

**Feature**: Tool Code Generation and Registration
**Date**: 2025-09-17
**Estimated Time**: 15 minutes

## Prerequisites

- Python 3.13+ with uv package manager
- Existing FastAPI webhook server with @vapi_function decorators
- Vapi platform account with API key
- (Optional) Ngrok account for staging deployment

## Quick Start Guide

### 1. Environment Setup (2 minutes)

```bash
# Set your Vapi API key
export VAPI_API_KEY="your_vapi_api_key_here"

# For staging deployments, set ngrok token
export NGROK_AUTHTOKEN="your_ngrok_token_here"

# Verify uv is installed
uv --version
```

### 2. Generate Tool Code (1 minute)

Generate Python code with CreateFunctionToolDto objects:

```bash
# Basic code generation
uv run codegen

# Custom output directory
uv run codegen --output-dir ./my-tools --module-name vapi_tools
```

**Expected Output**:
```
✅ Code generation completed
📁 Output directory: ./generated
🔧 Generated 3 tool definitions
📝 Module: generated_tools.py
```

### 3. Development Mode Registration (3 minutes)

Register tools with local development server:

```bash
# Start local server and register tools
uv run migrate --dev

# Custom port
uv run migrate --dev --port 8080
```

**What happens**:
1. Starts local FastAPI server on localhost:8000
2. Generates tools with localhost webhook URLs
3. Registers tools with Vapi platform
4. Keeps server running for webhook calls

**Expected Output**:
```
🚀 Tool migration completed
🌍 Environment: development
📊 Registered 3 tools successfully
🔗 Server URL: http://localhost:8000
📋 Tool IDs: ["tool_123", "tool_456", "tool_789"]
```

### 4. Staging Deployment (5 minutes)

Deploy with public ngrok tunnel:

```bash
# Start server with ngrok tunnel
uv run migrate --staging

# With custom ngrok token
uv run migrate --staging --ngrok-token your_token_here
```

**What happens**:
1. Starts local FastAPI server
2. Creates ngrok tunnel to expose server publicly
3. Registers tools with public webhook URLs
4. Maintains tunnel for external webhook calls

**Expected Output**:
```
🚀 Tool migration completed
🌍 Environment: staging
📊 Registered 3 tools successfully
🔗 Server URL: https://abc123.ngrok.io
📋 Tool IDs: ["tool_abc", "tool_def", "tool_ghi"]
```

### 5. Production Deployment (2 minutes)

Register tools with external server:

```bash
# Use external server URL
uv run migrate --server-url https://your-api.example.com

# Or set environment variable
export SERVER_URL="https://your-api.example.com"
uv run migrate
```

**What happens**:
1. Uses provided server URL for webhooks
2. Registers tools with production endpoints
3. Exits after successful registration

### 6. Verification (2 minutes)

Test your registered tools:

```bash
# Check generated code
cat ./generated/generated_tools.py

# Verify tool metadata
python -c "
from generated.generated_tools import get_tool_metadata
import json
print(json.dumps(get_tool_metadata(), indent=2))
"
```

## Common Usage Patterns

### Continuous Development Workflow

```bash
# 1. Update @vapi_function decorators in your code
# 2. Regenerate and register tools
uv run migrate --dev

# The server stays running for immediate testing
```

### Staging Testing

```bash
# Deploy to staging with ngrok
uv run migrate --staging

# Test with external clients via public URL
# Kill process when done (Ctrl+C)
```

### Production Release

```bash
# Deploy to production
uv run migrate --server-url https://your-production-api.com

# Tools are registered, server lifecycle managed externally
```

### Code-Only Generation

```bash
# Generate code without registration
uv run codegen --output-dir ./tools

# Review generated code before registration
cat ./tools/generated_tools.py

# Register later when ready
uv run migrate --dev
```

## Troubleshooting

### Common Issues

**API Key Error**:
```
❌ Tool migration failed: VAPI_API_KEY environment variable not set
```
**Solution**: Set `export VAPI_API_KEY="your_key"`

**Port Already in Use**:
```
❌ Tool migration failed: Port 8000 is already in use
```
**Solution**: Use different port `uv run migrate --dev --port 8001`

**Ngrok Token Missing**:
```
❌ Tool migration failed: Ngrok token required for staging mode
```
**Solution**: Set `export NGROK_AUTHTOKEN="your_token"` or use `--ngrok-token`

**No Functions Found**:
```
✅ Code generation completed
🔧 Generated 0 tool definitions
```
**Solution**: Ensure @vapi_function decorators are present in scanned directory

### Debug Mode

```bash
# Generate code with verbose output
uv run codegen --scan-path ./src --output-dir ./debug-tools

# Check what functions were discovered
python -c "
import sys
sys.path.append('./debug-tools')
from generated_tools import get_tool_metadata
for tool in get_tool_metadata():
    print(f'Found: {tool[\"name\"]} in {tool[\"module_path\"]}')
"
```

## Integration Testing

### Test Generated Tools

```python
# test_generated_tools.py
import pytest
from generated.generated_tools import generate_tools, get_tool_metadata

def test_tool_generation():
    tools = generate_tools("https://test.example.com")
    assert len(tools) > 0

    # Verify first tool structure
    tool = tools[0]
    assert hasattr(tool, 'function')
    assert hasattr(tool, 'server')
    assert tool.server.url.startswith("https://test.example.com")

def test_metadata_consistency():
    metadata = get_tool_metadata()
    tools = generate_tools("https://test.example.com")

    assert len(metadata) == len(tools)

    for meta, tool in zip(metadata, tools):
        assert meta['name'] == tool.function.name
```

### Test Registration Flow

```python
# test_registration.py
import pytest
from unittest.mock import AsyncMock, patch
from generated.generated_tools import register_tools

@pytest.mark.asyncio
async def test_registration_success():
    with patch('generated.generated_tools.Vapi') as mock_vapi:
        # Mock successful registration
        mock_client = AsyncMock()
        mock_client.tools.create.return_value.id = "test_tool_123"
        mock_vapi.return_value = mock_client

        results = await register_tools("fake_key", "https://test.com")

        assert len(results) > 0
        assert all(r['status'] == 'success' for r in results)
```

## Next Steps

1. **Configure CI/CD**: Add `uv run migrate` to deployment pipeline
2. **Monitor Tools**: Set up logging for webhook calls
3. **Update Documentation**: Document new CLI commands for your team
4. **Backup Strategy**: Store tool IDs for rollback scenarios

## Support

- Check generated code in `./generated/` directory
- Review logs for registration errors
- Verify webhook URLs are accessible
- Test with `uv run codegen` first for debugging

---

**Total Time**: ~15 minutes for complete setup and deployment
**Result**: Automated tool registration across all environments