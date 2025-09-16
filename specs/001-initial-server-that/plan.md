# Implementation Plan: Vapi Webhook Server for Custom Tools

**Branch**: `001-initial-server-that` | **Date**: 2025-01-17 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/001-initial-server-that/spec.md`

## Execution Flow (/plan command scope)
```
1. Load feature spec from Input path
   → If not found: ERROR "No feature spec at {path}"
2. Fill Technical Context (scan for NEEDS CLARIFICATION)
   → Detect Project Type from context (web=frontend+backend, mobile=app+api)
   → Set Structure Decision based on project type
3. Fill the Constitution Check section based on the content of the constitution document.
4. Evaluate Constitution Check section below
   → If violations exist: Document in Complexity Tracking
   → If no justification possible: ERROR "Simplify approach first"
   → Update Progress Tracking: Initial Constitution Check
5. Execute Phase 0 → research.md
   → If NEEDS CLARIFICATION remain: ERROR "Resolve unknowns"
6. Execute Phase 1 → contracts, data-model.md, quickstart.md, agent-specific template file (e.g., `CLAUDE.md` for Claude Code, `.github/copilot-instructions.md` for GitHub Copilot, or `GEMINI.md` for Gemini CLI).
7. Re-evaluate Constitution Check section
   → If new violations: Refactor design, return to Phase 1
   → Update Progress Tracking: Post-Design Constitution Check
8. Plan Phase 2 → Describe task generation approach (DO NOT create tasks.md)
9. STOP - Ready for /tasks command
```

**IMPORTANT**: The /plan command STOPS at step 7. Phases 2-4 are executed by other commands:
- Phase 2: /tasks command creates tasks.md
- Phase 3-4: Implementation execution (manual or via tools)

## Summary
Create a FastAPI webhook server that receives Vapi custom tool requests, executes function calls based on the provided function name, and returns properly formatted responses. The server will initially support three dummy functions (1 sync, 2 async) for testing Vapi integration.

## Technical Context
**Language/Version**: Python 3.13
**Primary Dependencies**: FastAPI, Pydantic, uvicorn
**Storage**: N/A (stateless initially, logs to stdout)
**Testing**: pytest with httpx for async testing
**Target Platform**: Linux server (containerizable)
**Project Type**: single - API server only
**Performance Goals**: <1 second response time
**Constraints**: Must return HTTP 200 for all responses (errors in body)
**Scale/Scope**: Single concurrent request initially

## Constitution Check
*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### I. API-First Design
- ✅ All functionality exposed through RESTful endpoints
- ✅ Clear request/response contracts using Pydantic models
- ✅ OpenAPI documentation auto-generated

### II. Async by Default
- ✅ Use async/await for all I/O operations
- ✅ Leverage FastAPI's async capabilities
- ✅ Non-blocking operations wherever possible

### III. Validation & Type Safety
- ✅ Pydantic models for all request/response data
- ✅ Type hints throughout the codebase
- ✅ Input validation at API boundaries

### IV. Error Handling
- ✅ Structured error responses with proper HTTP status codes (200 per Vapi)
- ✅ Global exception handlers for consistency
- ✅ Detailed logging for debugging

### V. Simplicity
- ✅ Start with minimal viable endpoints (single webhook endpoint)
- ✅ Add complexity only when needed (3 dummy functions initially)
- ✅ Clear separation of concerns

## Project Structure

### Documentation (this feature)
```
specs/001-initial-server-that/
├── plan.md              # This file (/plan command output)
├── research.md          # Phase 0 output (/plan command)
├── data-model.md        # Phase 1 output (/plan command)
├── quickstart.md        # Phase 1 output (/plan command)
├── contracts/           # Phase 1 output (/plan command)
└── tasks.md             # Phase 2 output (/tasks command - NOT created by /plan)
```

### Source Code (repository root)
```
# Option 1: Single project (DEFAULT)
src/
├── models/
│   └── vapi.py          # Pydantic models for Vapi requests/responses
├── services/
│   └── functions.py     # Function registry and execution logic
├── api/
│   └── webhook.py       # FastAPI webhook endpoint
└── main.py              # FastAPI app initialization

tests/
├── contract/
│   └── test_vapi_webhook.py
├── integration/
│   └── test_function_calls.py
└── unit/
    └── test_functions.py
```

**Structure Decision**: Option 1 - Single project structure (API server only)

## Phase 0: Outline & Research
1. **Extract unknowns from Technical Context** above:
   - All technical context is resolved based on spec and constitution

2. **Generate and dispatch research agents**:
   ```
   Task: "Research Vapi webhook request/response format details"
   Task: "Find best practices for FastAPI webhook endpoints"
   Task: "Research async function handling patterns in FastAPI"
   ```

3. **Consolidate findings** in `research.md` using format:
   - Decision: [what was chosen]
   - Rationale: [why chosen]
   - Alternatives considered: [what else evaluated]

**Output**: research.md with all NEEDS CLARIFICATION resolved

## Phase 1: Design & Contracts
*Prerequisites: research.md complete*

1. **Extract entities from feature spec** → `data-model.md`:
   - VapiToolCallRequest: Incoming webhook request structure
   - VapiToolCallResponse: Response structure with results array
   - ToolCall: Individual tool call with id, name, arguments
   - FunctionResult: Result of function execution

2. **Generate API contracts** from functional requirements:
   - POST /webhook/vapi - Main webhook endpoint
   - GET /health - Health check endpoint
   - Output OpenAPI schema to `/contracts/`

3. **Generate contract tests** from contracts:
   - Test valid function call request/response
   - Test invalid function name handling
   - Test malformed request handling
   - Tests must fail (no implementation yet)

4. **Extract test scenarios** from user stories:
   - Sync function execution scenario
   - Async function execution scenario
   - Error handling scenario

5. **Update agent file incrementally** (O(1) operation):
   - Run `.specify/scripts/bash/update-agent-context.sh claude`
   - Add FastAPI, Pydantic, pytest context
   - Document Vapi integration specifics

**Output**: data-model.md, /contracts/*, failing tests, quickstart.md, CLAUDE.md updates

## Phase 2: Task Planning Approach
*This section describes what the /tasks command will do - DO NOT execute during /plan*

**Task Generation Strategy**:
- Load `.specify/templates/tasks-template.md` as base
- Generate tasks from Phase 1 design docs (contracts, data model, quickstart)
- Each contract → contract test task [P]
- Each entity → model creation task [P]
- Each user story → integration test task
- Implementation tasks to make tests pass

**Ordering Strategy**:
- TDD order: Tests before implementation
- Dependency order: Models before services before API
- Mark [P] for parallel execution (independent files)

**Estimated Output**: 15-20 numbered, ordered tasks in tasks.md

**IMPORTANT**: This phase is executed by the /tasks command, NOT by /plan

## Phase 3+: Future Implementation
*These phases are beyond the scope of the /plan command*

**Phase 3**: Task execution (/tasks command creates tasks.md)
**Phase 4**: Implementation (execute tasks.md following constitutional principles)
**Phase 5**: Validation (run tests, execute quickstart.md, performance validation)

## Complexity Tracking
*Fill ONLY if Constitution Check has violations that must be justified*

No violations - all constitutional principles are followed.

## Progress Tracking
*This checklist is updated during execution flow*

**Phase Status**:
- [x] Phase 0: Research complete (/plan command)
- [x] Phase 1: Design complete (/plan command)
- [x] Phase 2: Task planning complete (/plan command - describe approach only)
- [ ] Phase 3: Tasks generated (/tasks command)
- [ ] Phase 4: Implementation complete
- [ ] Phase 5: Validation passed

**Gate Status**:
- [x] Initial Constitution Check: PASS
- [x] Post-Design Constitution Check: PASS
- [x] All NEEDS CLARIFICATION resolved
- [x] Complexity deviations documented (none)

---
*Based on Constitution v1.0.0 - See `.specify/memory/constitution.md`*