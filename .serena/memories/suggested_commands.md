# Suggested Commands for Auto-Agent Development

## Running the Application
```bash
python main.py
```

## Python Package Management
Since this project uses pyproject.toml, you can use modern Python tools:
```bash
# Install in development mode
pip install -e .

# Build the package
python -m build
```

## Virtual Environment (Recommended)
```bash
# Create virtual environment
python3.13 -m venv .venv

# Activate on macOS/Linux
source .venv/bin/activate

# Deactivate
deactivate
```

## System Utilities (macOS/Darwin)
- `ls -la` - List files with details
- `find . -name "*.py"` - Find Python files
- `grep -r "pattern" .` - Search for patterns in files
- `git status` - Check git status
- `git diff` - View changes
- `git add -A` - Stage all changes
- `git commit -m "message"` - Commit changes

## Note
No testing, linting, or formatting tools are currently configured. These should be added as the project develops.