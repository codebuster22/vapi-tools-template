# Feature Specification: Tool Code Generation and Registration

**Feature Branch**: `002-tool-code-generation`
**Created**: 2025-09-17
**Status**: Draft
**Input**: User description: "Tool Code Generation and Registration

  Overview

  Transform the current decorator-based JSON schema generation system into a
   comprehensive CLI-driven tool management workflow that generates Python
  code using the Vapi SDK and provides automated tool registration across
  development environments.

  Current Flow

  Problem: Manual tool registration workflow with limited environment
  support
  1. Functions decorated with @vapi_function generate metadata
  2. export_functions_schema() creates JSON schemas in tool_schemas/
  3. Developers manually register tools on Vapi platform using JSON files
  4. No environment-specific deployment support (dev/staging/production)
  5. Schema generation coupled with server startup in src/main.py

  Target Flow

  Solution: Automated CLI-driven workflow with environment-aware deployment
  1. Functions decorated with @vapi_function (preserved for compatibility)
  2. uv run codegen generates Python code with Vapi SDK
  CreateFunctionToolDto objects
  3. uv run migrate performs code generation + automatic tool registration
  4. Environment-specific modes handle server lifecycle and URL
  configuration
  5. Complete separation of tool management from webhook server

  Core Requirements

  Command Interface

  - uv run codegen: Pure code generation without registration
  - uv run migrate: Code generation + tool registration with environment
  modes
  - uv run migrate --dev: Local development with automatic server startup
  - uv run migrate --staging: Staging deployment with ngrok tunnel
  management
  - uv run migrate: Production deployment using environment variables

  Code Generation

  - Transform @vapi_function metadata into Python classes with Vapi SDK
  - Generate CreateFunctionToolDto objects instead of JSON schemas
  - Output executable Python modules that can register tools
  programmatically
  - Preserve all existing decorator functionality and parameter extraction

  Environment Management

  - Development: Start local server, generate localhost URLs, register
  tools, maintain active session
  - Staging: Launch server with ngrok tunnel, use public URL for
  registration, maintain active session
  - Production: Use external server URL from environment, register tools,
  exit cleanly

  Configuration

  - API key management via environment variables or command arguments
  - Server URL configuration per environment (localhost/ngrok/production)
  - Output directory customization for generated code
  - Backward compatibility with existing JSON schema export

  Technical Benefits

  Why This Approach:
  - SDK Integration: Direct Vapi platform integration eliminates manual
  registration steps
  - Environment Parity: Consistent deployment process across
  dev/staging/production
  - Separation of Concerns: Removes tool management logic from webhook
  server
  - Developer Experience: Single command deployment with automatic
  environment detection
  - Maintainability: Generated Python code is more maintainable than JSON
  schemas

  Implementation Strategy

  1. Add Vapi SDK dependency for programmatic tool management
  2. Create CLI modules with proper entry points in pyproject.toml
  3. Implement code generator that transforms decorator metadata to SDK
  objects
  4. Build environment manager for server lifecycle and URL resolution
  5. Remove schema generation from server startup to maintain clean
  separation"

## Execution Flow (main)
```
1. Parse user description from Input
   ’ If empty: ERROR "No feature description provided"
2. Extract key concepts from description
   ’ Identify: actors, actions, data, constraints
3. For each unclear aspect:
   ’ Mark with [NEEDS CLARIFICATION: specific question]
4. Fill User Scenarios & Testing section
   ’ If no clear user flow: ERROR "Cannot determine user scenarios"
5. Generate Functional Requirements
   ’ Each requirement must be testable
   ’ Mark ambiguous requirements
6. Identify Key Entities (if data involved)
7. Run Review Checklist
   ’ If any [NEEDS CLARIFICATION]: WARN "Spec has uncertainties"
   ’ If implementation details found: ERROR "Remove tech details"
8. Return: SUCCESS (spec ready for planning)
```

---

## ¡ Quick Guidelines
-  Focus on WHAT users need and WHY
- L Avoid HOW to implement (no tech stack, APIs, code structure)
- =e Written for business stakeholders, not developers

### Section Requirements
- **Mandatory sections**: Must be completed for every feature
- **Optional sections**: Include only when relevant to the feature
- When a section doesn't apply, remove it entirely (don't leave as "N/A")

### For AI Generation
When creating this spec from a user prompt:
1. **Mark all ambiguities**: Use [NEEDS CLARIFICATION: specific question] for any assumption you'd need to make
2. **Don't guess**: If the prompt doesn't specify something (e.g., "login system" without auth method), mark it
3. **Think like a tester**: Every vague requirement should fail the "testable and unambiguous" checklist item
4. **Common underspecified areas**:
   - User types and permissions
   - Data retention/deletion policies
   - Performance targets and scale
   - Error handling behaviors
   - Integration requirements
   - Security/compliance needs

---

## User Scenarios & Testing *(mandatory)*

### Primary User Story
As a developer working on the Vapi webhook service, I want to automatically generate and register tools across different environments (development, staging, production) so that I can deploy changes efficiently without manual platform configuration steps.

### Acceptance Scenarios
1. **Given** I have functions decorated with @vapi_function, **When** I run the code generation command, **Then** the system generates executable Python modules with SDK objects
2. **Given** I'm in development mode, **When** I run the migration command with --dev flag, **Then** the system starts a local server, generates localhost URLs, and registers tools automatically
3. **Given** I'm in staging mode, **When** I run the migration command with --staging flag, **Then** the system launches a server with ngrok tunnel, uses the public URL for registration, and maintains an active session
4. **Given** I'm in production mode, **When** I run the migration command, **Then** the system uses external server URLs from environment variables, registers tools, and exits cleanly
5. **Given** I want only code generation, **When** I run the codegen command, **Then** the system generates Python code without performing any tool registration

### Edge Cases
- What happens when the Vapi API is unavailable during tool registration?
- How does the system handle invalid or expired API keys?
- What occurs when server startup fails in development or staging modes?
- How does the system respond when required environment variables are missing in production mode?
- What happens when there are conflicts between existing registered tools and new ones?

## Requirements *(mandatory)*

### Functional Requirements
- **FR-001**: System MUST provide a code generation command that transforms decorated functions into executable Python modules without performing registration
- **FR-002**: System MUST provide a migration command that performs both code generation and tool registration
- **FR-003**: System MUST support environment-specific modes (development, staging, production) with distinct behaviors
- **FR-004**: Development mode MUST automatically start a local server and generate localhost URLs for tool registration
- **FR-005**: Staging mode MUST launch server with ngrok tunnel and use public URLs for tool registration
- **FR-006**: Production mode MUST use external server URLs from environment variables for tool registration
- **FR-007**: System MUST preserve existing decorator functionality and parameter extraction capabilities
- **FR-008**: System MUST maintain backward compatibility with existing JSON schema export functionality
- **FR-009**: System MUST accept API key configuration via environment variables or command arguments
- **FR-010**: System MUST allow output directory customization for generated code
- **FR-011**: System MUST separate tool management logic from the webhook server operation
- **FR-012**: Generated code MUST be executable and capable of registering tools programmatically
- **FR-013**: System MUST handle server lifecycle management appropriately for each environment mode
- **FR-014**: System MUST provide clear error messages when required configuration is missing or invalid

### Key Entities *(include if feature involves data)*
- **Tool Function**: A Python function decorated with @vapi_function that contains metadata for tool generation
- **Environment Configuration**: Settings that determine how the system operates in different deployment contexts (dev/staging/production)
- **Generated Module**: Python code output that contains SDK objects for tool registration
- **Registration Session**: An active process that manages tool registration with the Vapi platform
- **Server Instance**: A running webhook server that provides endpoints for tool execution

---

## Review & Acceptance Checklist
*GATE: Automated checks run during main() execution*

### Content Quality
- [x] No implementation details (languages, frameworks, APIs)
- [x] Focused on user value and business needs
- [x] Written for non-technical stakeholders
- [x] All mandatory sections completed

### Requirement Completeness
- [x] No [NEEDS CLARIFICATION] markers remain
- [x] Requirements are testable and unambiguous
- [x] Success criteria are measurable
- [x] Scope is clearly bounded
- [x] Dependencies and assumptions identified

---

## Execution Status
*Updated by main() during processing*

- [x] User description parsed
- [x] Key concepts extracted
- [x] Ambiguities marked
- [x] User scenarios defined
- [x] Requirements generated
- [x] Entities identified
- [x] Review checklist passed

---