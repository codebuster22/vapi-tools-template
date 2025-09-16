# Tasks: Vapi Webhook Server for Custom Tools

**Input**: Design documents from `/specs/001-initial-server-that/`
**Prerequisites**: plan.md, research.md, data-model.md, contracts/openapi.yaml

## Execution Flow (main)
```
1. Load plan.md from feature directory
   → Tech stack: Python 3.13, FastAPI, Pydantic, uvicorn
   → Structure: Single project (src/, tests/)
2. Load design documents:
   → data-model.md: 6 entities identified
   → contracts/openapi.yaml: 2 endpoints (/webhook/vapi, /health)
   → quickstart.md: Test scenarios extracted
3. Generate tasks by category:
   → Setup: project structure, dependencies, configuration
   → Tests: contract tests, integration tests (TDD)
   → Core: models, services, API endpoints
   → Integration: logging, error handling
   → Polish: documentation, performance validation
4. Applied task rules:
   → Different files marked [P] for parallel execution
   → Tests before implementation (TDD mandatory)
5. Tasks numbered T001-T020
6. Dependencies mapped and validated
7. Parallel execution examples provided
8. Validation complete: All requirements covered
```

## Format: `[ID] [P?] Description`
- **[P]**: Can run in parallel (different files, no dependencies)
- Include exact file paths in descriptions

## Path Conventions
- **Single project**: `src/`, `tests/` at repository root
- All paths relative to repository root: `/Users/0xmihir/Desktop/chain-labs/voice-agents/auto-agent/`

## Phase 3.1: Setup
- [ ] T001 Create project structure with src/ and tests/ directories per implementation plan
- [ ] T002 Initialize Python 3.13 project with FastAPI, Pydantic, uvicorn, pytest, httpx dependencies in pyproject.toml
- [ ] T003 [P] Configure Python formatting and linting (black, ruff) in pyproject.toml

## Phase 3.2: Tests First (TDD) ⚠️ MUST COMPLETE BEFORE 3.3
**CRITICAL: These tests MUST be written and MUST FAIL before ANY implementation**
- [ ] T004 [P] Contract test POST /webhook/vapi endpoint in tests/contract/test_vapi_webhook.py
- [ ] T005 [P] Contract test GET /health endpoint in tests/contract/test_health.py
- [ ] T006 [P] Integration test sync function execution in tests/integration/test_sync_functions.py
- [ ] T007 [P] Integration test async function execution in tests/integration/test_async_functions.py
- [ ] T008 [P] Integration test error handling scenarios in tests/integration/test_error_handling.py
- [ ] T009 [P] Unit tests for function registry in tests/unit/test_function_registry.py

## Phase 3.3: Core Implementation (ONLY after tests are failing)
- [ ] T010 [P] Pydantic models (ToolCall, VapiMessage, VapiWebhookRequest, ToolResult, VapiWebhookResponse) in src/models/vapi.py
- [ ] T011 [P] Function registry and execution service in src/services/functions.py
- [ ] T012 [P] Three dummy functions (sync_dummy_function, async_dummy_function_1, async_dummy_function_2) in src/services/dummy_functions.py
- [ ] T013 FastAPI webhook endpoint POST /webhook/vapi in src/api/webhook.py
- [ ] T014 FastAPI health endpoint GET /health in src/api/health.py
- [ ] T015 FastAPI application initialization and configuration in src/main.py

## Phase 3.4: Integration
- [ ] T016 Global exception handler for consistent error responses in src/api/exceptions.py
- [ ] T017 Request/response logging middleware in src/api/middleware.py
- [ ] T018 CORS configuration for frontend access in src/main.py

## Phase 3.5: Polish
- [ ] T019 [P] Performance validation tests (<1 second response time) in tests/performance/test_response_time.py
- [ ] T020 [P] Update CLAUDE.md with implementation details and running instructions

## Dependencies
- Setup (T001-T003) before everything
- Tests (T004-T009) before implementation (T010-T018)
- Models (T010) before services (T011-T012)
- Services (T011-T012) before API endpoints (T013-T015)
- Core implementation (T010-T015) before integration (T016-T018)
- Everything before polish (T019-T020)

### Specific Dependencies
- T011 requires T010 (services need models)
- T013-T014 require T010, T011 (endpoints need models and services)
- T015 requires T013-T014 (app initialization needs endpoints)
- T016-T017 require T015 (middleware needs app)
- T018 requires T015 (CORS config in main app)

## Parallel Execution Examples

### Phase 3.2: All Tests (T004-T009)
```bash
# Launch contract tests together:
Task: "Contract test POST /webhook/vapi endpoint in tests/contract/test_vapi_webhook.py"
Task: "Contract test GET /health endpoint in tests/contract/test_health.py"

# Launch integration tests together:
Task: "Integration test sync function execution in tests/integration/test_sync_functions.py"
Task: "Integration test async function execution in tests/integration/test_async_functions.py"
Task: "Integration test error handling scenarios in tests/integration/test_error_handling.py"

# Launch unit tests separately:
Task: "Unit tests for function registry in tests/unit/test_function_registry.py"
```

### Phase 3.3: Core Models and Services (T010-T012)
```bash
# Launch independent file tasks together:
Task: "Pydantic models in src/models/vapi.py"
Task: "Function registry and execution service in src/services/functions.py"
Task: "Three dummy functions in src/services/dummy_functions.py"
```

### Phase 3.5: Polish Tasks (T019-T020)
```bash
# Launch independent polish tasks:
Task: "Performance validation tests in tests/performance/test_response_time.py"
Task: "Update CLAUDE.md with implementation details"
```

## Task Details

### T001: Create Project Structure
Create the following directory structure:
```
src/
├── models/
├── services/
├── api/
└── main.py
tests/
├── contract/
├── integration/
├── unit/
└── performance/
```

### T004: Contract Test - Vapi Webhook
Test the POST /webhook/vapi endpoint with:
- Valid sync function call request/response
- Valid async function call request/response
- Invalid function name handling
- Malformed request handling
- Multiple function calls in single request

### T010: Pydantic Models
Implement all data models from data-model.md:
- ToolCall with id, name, arguments
- VapiMessage with type, toolCallList
- VapiWebhookRequest with message
- ToolResult with toolCallId, result/error
- VapiWebhookResponse with results array

### T011: Function Registry
Implement function registry service with:
- Dictionary-based function storage
- Function registration method
- Function execution with sync/async detection
- Error handling for missing functions

### T013: Webhook Endpoint
Implement POST /webhook/vapi with:
- Request validation using Pydantic models
- Function lookup and execution
- Response formatting per Vapi requirements
- Error handling with HTTP 200 responses

## Validation Checklist
*GATE: Checked before task execution*

- [x] All contracts have corresponding tests (T004-T005)
- [x] All entities have model tasks (T010)
- [x] All tests come before implementation (T004-T009 before T010-T018)
- [x] Parallel tasks truly independent ([P] tasks use different files)
- [x] Each task specifies exact file path
- [x] No task modifies same file as another [P] task

## Expected Outcomes
After completing all tasks:
1. **Functional webhook server** responding to Vapi requests
2. **Three dummy functions** (1 sync, 2 async) returning function names
3. **Comprehensive test suite** with contract, integration, and unit tests
4. **Performance validated** sub-1 second response times
5. **Production ready** with error handling, logging, and CORS

## Quick Validation Commands
```bash
# After implementation:
uvicorn src.main:app --reload
curl http://localhost:8000/health
curl -X POST http://localhost:8000/webhook/vapi -H "Content-Type: application/json" -d '{"message":{"toolCallList":[{"id":"test","name":"sync_dummy_function","arguments":{}}]}}'
pytest tests/ -v
```