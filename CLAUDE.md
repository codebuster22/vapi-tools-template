# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Python 3.13 project called "auto-agent" located in the voice-agents directory. It's currently in initial development with minimal implementation.

## Development Commands

### Running the Application
```bash
python main.py
```

### Virtual Environment Setup
```bash
# Create and activate virtual environment
python3.13 -m venv .venv
source .venv/bin/activate  # macOS/Linux
```

### Package Management
```bash
# Install in development mode
pip install -e .

# Add dependencies to pyproject.toml under [project].dependencies
```

## Project Structure

- `main.py` - Entry point with main() function
- `pyproject.toml` - Modern Python packaging configuration
- `.mcp.json` - Serena MCP server configuration for IDE assistance

## MCP Server Integration

This project is configured with Serena MCP for intelligent code assistance. Use Serena's symbolic tools when:
- Exploring code structure: `get_symbols_overview`, `find_symbol`
- Making precise edits: `replace_symbol_body`, `insert_before_symbol`, `insert_after_symbol`
- Finding references: `find_referencing_symbols`
- Searching patterns: `search_for_pattern`

## Important Notes

- **No test/lint/format tools configured yet** - Manual verification required after changes
- **Python 3.13** - Latest features available
- **Early stage project** - Establish conventions as you build

## When Using Context7 MCP

Use Context7 MCP for fetching documentation about external libraries:
1. First use `resolve-library-id` to get the Context7-compatible library ID
2. Then use `get-library-docs` with that ID to fetch documentation

## Task Completion

Since no automated tools are configured:
1. Verify code runs: `python main.py`
2. Check for syntax errors
3. Review changes with `git status` and `git diff`
4. Only commit when explicitly requested by user