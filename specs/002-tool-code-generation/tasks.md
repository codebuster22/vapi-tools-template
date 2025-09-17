# Tasks: Tool Code Generation and Registration

**Input**: Design documents from `/specs/002-tool-code-generation/`
**Prerequisites**: plan.md, research.md, data-model.md, contracts/

## Execution Flow (main)
```
1. Load plan.md from feature directory ✅
   → Tech stack: Python 3.13, FastAPI, vapi-server-sdk, ngrok
   → Libraries: Pydantic, uvicorn, pytest, httpx
   → Structure: Single project with src/cli/ extension
2. Load design documents ✅
   → data-model.md: 4 entities + 2 enums → 6 model tasks
   → contracts/: 2 files → 2 contract test tasks
   → quickstart.md: 6 user scenarios → 6 integration test tasks
3. Generate tasks by category ✅
   → Setup: project dependencies, CLI entry points
   → Tests: CLI contract tests, generation tests, integration tests
   → Core: data models, function discovery, code generation, environment management
   → Integration: registration engine, server lifecycle
   → Polish: unit tests, performance validation
4. Apply task rules ✅
   → Different files = [P] for parallel execution
   → Tests before implementation (TDD approach)
   → Dependencies tracked and ordered
5. Tasks numbered T001-T042 ✅
6. Dependencies and parallel execution planned ✅
```

## Format: `[ID] [P?] Description`
- **[P]**: Can run in parallel (different files, no dependencies)
- Include exact file paths in descriptions

## Phase 3.1: Setup Dependencies

- [ ] T001 Add vapi-server-sdk and ngrok dependencies to pyproject.toml
- [ ] T002 Create CLI entry points for codegen and migrate commands in pyproject.toml
- [ ] T003 [P] Configure pytest settings for async testing in pyproject.toml
- [ ] T004 Create src/cli/ directory structure for command modules

## Phase 3.2: Tests First (TDD) ⚠️ MUST COMPLETE BEFORE 3.3
**CRITICAL: These tests MUST be written and MUST FAIL before ANY implementation**

### Contract Tests [P]
- [ ] T005 [P] Contract test for codegen CLI interface in tests/contract/test_codegen_cli.py
- [ ] T006 [P] Contract test for migrate CLI interface in tests/contract/test_migrate_cli.py
- [ ] T007 [P] Contract test for generated code module structure in tests/contract/test_generated_code.py

### Integration Tests [P]
- [ ] T008 [P] Integration test for environment setup workflow in tests/integration/test_environment_setup.py
- [ ] T009 [P] Integration test for development mode registration in tests/integration/test_dev_registration.py
- [ ] T010 [P] Integration test for staging mode with ngrok in tests/integration/test_staging_registration.py
- [ ] T011 [P] Integration test for production mode registration in tests/integration/test_production_registration.py
- [ ] T012 [P] Integration test for code generation workflow in tests/integration/test_code_generation.py
- [ ] T013 [P] Integration test for tool registration workflow in tests/integration/test_tool_registration.py

## Phase 3.3: Data Models (ONLY after tests are failing)

- [ ] T014 [P] EnvironmentMode enum in src/models/enums.py
- [ ] T015 [P] RegistrationStatus enum in src/models/enums.py
- [ ] T016 [P] VapiFunctionMetadata model in src/models/metadata.py
- [ ] T017 [P] EnvironmentConfig model in src/models/config.py
- [ ] T018 [P] GeneratedTool model in src/models/tools.py
- [ ] T019 [P] RegistrationResult model in src/models/results.py

## Phase 3.4: Core Implementation - Function Discovery

- [ ] T020 Function discovery service to scan for @vapi_function decorators in src/services/discovery.py
- [ ] T021 Metadata extraction service to parse function signatures and decorators in src/services/extraction.py
- [ ] T022 Parameter schema generator for OpenAI function format in src/services/schema_generator.py

## Phase 3.5: Core Implementation - Code Generation

- [ ] T023 Code generation engine to create Python modules in src/services/code_generator.py
- [ ] T024 CreateFunctionToolDto transformer in src/services/dto_transformer.py
- [ ] T025 Module template system for generated code in src/services/templates.py

## Phase 3.6: Core Implementation - CLI Commands

- [ ] T026 Codegen CLI command implementation in src/cli/codegen.py
- [ ] T027 Migrate CLI command implementation in src/cli/migrate.py
- [ ] T028 CLI argument validation and parsing in src/cli/validation.py
- [ ] T029 CLI output formatting and user feedback in src/cli/output.py

## Phase 3.7: Environment Management

- [ ] T030 Development environment manager with local server in src/services/environment/development.py
- [ ] T031 Staging environment manager with ngrok integration in src/services/environment/staging.py
- [ ] T032 Production environment manager with external URLs in src/services/environment/production.py
- [ ] T033 Server lifecycle management for dev/staging modes in src/services/server_manager.py

## Phase 3.8: Registration Engine

- [ ] T034 Vapi client initialization and configuration in src/services/vapi_client.py
- [ ] T035 Async tool registration engine in src/services/registration_engine.py
- [ ] T036 Registration error handling and retry logic in src/services/error_handler.py
- [ ] T037 Registration result collection and reporting in src/services/result_collector.py

## Phase 3.9: Integration & Orchestration

- [ ] T038 Main CLI orchestration to coordinate commands in src/cli/main.py
- [ ] T039 Configuration loading from environment and CLI args in src/services/config_loader.py
- [ ] T040 End-to-end workflow integration in src/services/workflow.py

## Phase 3.10: Polish & Validation

- [ ] T041 [P] Unit tests for model validation in tests/unit/test_models.py
- [ ] T042 [P] Performance validation for <1s generation, <5s registration in tests/performance/test_performance.py

## Dependencies

### Critical Path Dependencies
- T001-T004 (Setup) before all other tasks
- T005-T013 (Tests) before T014-T040 (Implementation)
- T014-T019 (Models) before T020-T040 (Services using models)
- T020-T025 (Discovery/Generation) before T026-T027 (CLI commands)
- T030-T033 (Environment) before T034-T037 (Registration)
- T026-T037 (Core) before T038-T040 (Integration)

### Parallel Execution Groups
1. **Setup Phase**: T001-T004 (sequential - same files)
2. **Contract Tests**: T005-T007 (parallel - different files)
3. **Integration Tests**: T008-T013 (parallel - different files)
4. **Data Models**: T014-T019 (parallel - different files)
5. **Discovery Services**: T020-T022 (sequential - related functionality)
6. **Generation Services**: T023-T025 (sequential - related functionality)
7. **CLI Commands**: T026-T029 (sequential - shared validation)
8. **Environment Managers**: T030-T032 (parallel - different files)
9. **Registration Services**: T034-T037 (sequential - interdependent)
10. **Polish Tests**: T041-T042 (parallel - different files)

## Parallel Execution Examples

### Contract Tests (After Setup)
```bash
# Launch T005-T007 together:
Task: "Contract test for codegen CLI interface in tests/contract/test_codegen_cli.py"
Task: "Contract test for migrate CLI interface in tests/contract/test_migrate_cli.py"
Task: "Contract test for generated code module structure in tests/contract/test_generated_code.py"
```

### Integration Tests (After Contract Tests)
```bash
# Launch T008-T013 together:
Task: "Integration test for environment setup workflow in tests/integration/test_environment_setup.py"
Task: "Integration test for development mode registration in tests/integration/test_dev_registration.py"
Task: "Integration test for staging mode with ngrok in tests/integration/test_staging_registration.py"
Task: "Integration test for production mode registration in tests/integration/test_production_registration.py"
Task: "Integration test for code generation workflow in tests/integration/test_code_generation.py"
Task: "Integration test for tool registration workflow in tests/integration/test_tool_registration.py"
```

### Data Models (After Tests)
```bash
# Launch T014-T019 together:
Task: "EnvironmentMode enum in src/models/enums.py"
Task: "RegistrationStatus enum in src/models/enums.py"
Task: "VapiFunctionMetadata model in src/models/metadata.py"
Task: "EnvironmentConfig model in src/models/config.py"
Task: "GeneratedTool model in src/models/tools.py"
Task: "RegistrationResult model in src/models/results.py"
```

### Environment Managers (After Models)
```bash
# Launch T030-T032 together:
Task: "Development environment manager with local server in src/services/environment/development.py"
Task: "Staging environment manager with ngrok integration in src/services/environment/staging.py"
Task: "Production environment manager with external URLs in src/services/environment/production.py"
```

## Validation Checklist

- [x] All contracts have corresponding tests (T005-T007)
- [x] All entities have model tasks (T014-T019)
- [x] All tests come before implementation (T005-T013 before T014+)
- [x] Parallel tasks truly independent (different files)
- [x] Each task specifies exact file path
- [x] No task modifies same file as another [P] task
- [x] CLI commands tested through contract tests
- [x] Integration scenarios from quickstart covered
- [x] Performance requirements validated (T042)

## Notes
- All contract and integration tests MUST fail before implementation begins
- CLI entry points in pyproject.toml enable `uv run codegen` and `uv run migrate`
- Environment managers handle server lifecycle for dev/staging modes
- Registration engine supports async operations with error handling
- Generated code follows contracts in generated-code.yaml
- Performance targets: <1 second code generation, <5 seconds tool registration

## File Structure After Completion
```
src/
├── cli/
│   ├── __init__.py
│   ├── main.py              # T038 - CLI orchestration
│   ├── codegen.py           # T026 - Codegen command
│   ├── migrate.py           # T027 - Migrate command
│   ├── validation.py        # T028 - Argument validation
│   └── output.py            # T029 - Output formatting
├── models/
│   ├── __init__.py
│   ├── enums.py             # T014-T015 - Enums
│   ├── metadata.py          # T016 - VapiFunctionMetadata
│   ├── config.py            # T017 - EnvironmentConfig
│   ├── tools.py             # T018 - GeneratedTool
│   └── results.py           # T019 - RegistrationResult
└── services/
    ├── __init__.py
    ├── discovery.py         # T020 - Function discovery
    ├── extraction.py        # T021 - Metadata extraction
    ├── schema_generator.py  # T022 - Parameter schemas
    ├── code_generator.py    # T023 - Code generation
    ├── dto_transformer.py   # T024 - DTO transformation
    ├── templates.py         # T025 - Module templates
    ├── server_manager.py    # T033 - Server lifecycle
    ├── vapi_client.py       # T034 - Vapi client
    ├── registration_engine.py # T035 - Registration
    ├── error_handler.py     # T036 - Error handling
    ├── result_collector.py  # T037 - Result collection
    ├── config_loader.py     # T039 - Configuration
    ├── workflow.py          # T040 - End-to-end workflow
    └── environment/
        ├── __init__.py
        ├── development.py   # T030 - Dev environment
        ├── staging.py       # T031 - Staging environment
        └── production.py    # T032 - Production environment

tests/
├── contract/                # T005-T007
├── integration/             # T008-T013
├── unit/                    # T041
└── performance/             # T042
```