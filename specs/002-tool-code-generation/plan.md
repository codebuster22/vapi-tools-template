
# Implementation Plan: Tool Code Generation and Registration

**Branch**: `002-tool-code-generation` | **Date**: 2025-09-17 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/002-tool-code-generation/spec.md`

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
Transform the current decorator-based JSON schema generation system into a comprehensive CLI-driven tool management workflow that generates Python code using the Vapi SDK and provides automated tool registration across development environments. The primary requirement is to create `uv run codegen` and `uv run migrate` commands that eliminate manual tool registration steps by generating CreateFunctionToolDto objects and handling environment-specific deployment (dev/staging/production).

## Technical Context
**Language/Version**: Python 3.13
**Primary Dependencies**: FastAPI, Pydantic, uvicorn, vapi-server-sdk, ngrok
**Storage**: File-based (generated Python modules, existing @vapi_function decorators)
**Testing**: pytest with httpx for async testing
**Target Platform**: Cross-platform CLI tool (macOS, Linux, Windows)
**Project Type**: single - CLI tool extension to existing FastAPI webhook server
**Performance Goals**: <1 second for code generation, <5 seconds for tool registration
**Constraints**: Must preserve existing @vapi_function decorator functionality, maintain backward compatibility with JSON schema export
**Scale/Scope**: Support for dozens of @vapi_function decorated functions, multiple deployment environments

**Implementation Context**: User provided examples show class-based VapiToolManager using vapi-server-sdk to create CreateFunctionToolDto objects. Feature requires function-based approach with CLI commands for automated code generation and registration across dev/staging/production environments.

## Constitution Check
*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**I. API-First Design**: ✅ PASS - CLI commands will have clear contracts, generated code creates structured SDK objects
**II. Async by Default**: ✅ PASS - Tool registration will use async Vapi SDK calls, server management uses async patterns
**III. Validation & Type Safety**: ✅ PASS - Generated code uses Pydantic models, CLI uses type hints for all parameters
**IV. Error Handling**: ✅ PASS - Clear error messages for missing config, API failures, server startup issues
**V. Simplicity**: ✅ PASS - Minimal CLI commands (codegen, migrate), clear separation from webhook server

**Constitutional Compliance**: All principles satisfied. Feature enhances existing FastAPI patterns without violation.

## Project Structure

### Documentation (this feature)
```
specs/[###-feature]/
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
├── services/
├── cli/
└── lib/

tests/
├── contract/
├── integration/
└── unit/

# Option 2: Web application (when "frontend" + "backend" detected)
backend/
├── src/
│   ├── models/
│   ├── services/
│   └── api/
└── tests/

frontend/
├── src/
│   ├── components/
│   ├── pages/
│   └── services/
└── tests/

# Option 3: Mobile + API (when "iOS/Android" detected)
api/
└── [same as backend above]

ios/ or android/
└── [platform-specific structure]
```

**Structure Decision**: Option 1 (Single project) - CLI tool extension to existing FastAPI webhook server

## Phase 0: Outline & Research
1. **Extract unknowns from Technical Context** above:
   - For each NEEDS CLARIFICATION → research task
   - For each dependency → best practices task
   - For each integration → patterns task

2. **Generate and dispatch research agents**:
   ```
   For each unknown in Technical Context:
     Task: "Research {unknown} for {feature context}"
   For each technology choice:
     Task: "Find best practices for {tech} in {domain}"
   ```

3. **Consolidate findings** in `research.md` using format:
   - Decision: [what was chosen]
   - Rationale: [why chosen]
   - Alternatives considered: [what else evaluated]

**Output**: research.md with all NEEDS CLARIFICATION resolved

## Phase 1: Design & Contracts
*Prerequisites: research.md complete*

1. **Extract entities from feature spec** → `data-model.md`:
   - Entity name, fields, relationships
   - Validation rules from requirements
   - State transitions if applicable

2. **Generate API contracts** from functional requirements:
   - For each user action → endpoint
   - Use standard REST/GraphQL patterns
   - Output OpenAPI/GraphQL schema to `/contracts/`

3. **Generate contract tests** from contracts:
   - One test file per endpoint
   - Assert request/response schemas
   - Tests must fail (no implementation yet)

4. **Extract test scenarios** from user stories:
   - Each story → integration test scenario
   - Quickstart test = story validation steps

5. **Update agent file incrementally** (O(1) operation):
   - Run `.specify/scripts/bash/update-agent-context.sh claude` for your AI assistant
   - If exists: Add only NEW tech from current plan
   - Preserve manual additions between markers
   - Update recent changes (keep last 3)
   - Keep under 150 lines for token efficiency
   - Output to repository root

**Output**: data-model.md, /contracts/*, failing tests, quickstart.md, agent-specific file

## Phase 2: Task Planning Approach
*This section describes what the /tasks command will do - DO NOT execute during /plan*

**Task Generation Strategy**:
- Load `.specify/templates/tasks-template.md` as base
- Generate tasks from Phase 1 design docs (contracts, data model, quickstart)
- CLI interface contracts → CLI implementation tasks
- Generated code contracts → code generation engine tasks
- Data model entities → Pydantic model creation tasks [P]
- Environment management → server lifecycle tasks
- Registration flow → async tool registration tasks
- Integration scenarios from quickstart → end-to-end test tasks

**Ordering Strategy**:
- Foundation first: Data models and core utilities
- CLI infrastructure: Argument parsing and configuration validation
- Code generation engine: Function discovery and DTO transformation
- Environment management: Server lifecycle and URL generation
- Registration logic: Async Vapi SDK integration
- Integration tests: End-to-end workflow validation
- Mark [P] for parallel execution (independent modules)

**Specific Task Categories**:
1. **Data Models** (4 tasks) [P]: VapiFunctionMetadata, EnvironmentConfig, GeneratedTool, RegistrationResult
2. **CLI Interface** (6 tasks): codegen command, migrate command, argument validation, environment detection
3. **Code Generation** (8 tasks): Function discovery, metadata extraction, DTO transformation, module generation
4. **Environment Management** (6 tasks): Development server, staging ngrok, production validation, URL generation
5. **Registration Engine** (6 tasks): Vapi client setup, async registration, error handling, result collection
6. **Integration Tests** (8 tasks): CLI contract tests, generation tests, registration tests, environment tests

**Estimated Output**: 38 numbered, ordered tasks in tasks.md

**Key Dependencies**:
- Data models must complete before CLI and generation tasks
- CLI argument parsing before environment management
- Code generation before registration engine
- All core components before integration tests

**IMPORTANT**: This phase is executed by the /tasks command, NOT by /plan

## Phase 3+: Future Implementation
*These phases are beyond the scope of the /plan command*

**Phase 3**: Task execution (/tasks command creates tasks.md)  
**Phase 4**: Implementation (execute tasks.md following constitutional principles)  
**Phase 5**: Validation (run tests, execute quickstart.md, performance validation)

## Complexity Tracking
*Fill ONLY if Constitution Check has violations that must be justified*

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| [e.g., 4th project] | [current need] | [why 3 projects insufficient] |
| [e.g., Repository pattern] | [specific problem] | [why direct DB access insufficient] |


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
- [ ] Complexity deviations documented

---
*Based on Constitution v2.1.1 - See `/memory/constitution.md`*
