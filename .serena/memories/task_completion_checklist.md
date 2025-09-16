# Task Completion Checklist

## When Completing a Task

Since no testing, linting, or formatting tools are currently configured in this project, the following basic checks should be performed:

1. **Code Verification**
   - Ensure the code runs without errors: `python main.py`
   - Check for syntax errors
   - Verify the implementation meets requirements

2. **Git Operations** (if changes were made)
   - Review changes: `git status` and `git diff`
   - Stage changes: `git add -A`
   - Do NOT commit unless explicitly requested by the user

3. **Future Considerations**
   As the project grows, consider adding:
   - Unit tests with pytest
   - Linting with ruff or pylint
   - Formatting with black
   - Type checking with mypy

## Important Notes
- Since there are no configured test/lint commands yet, manual verification is required
- Ask the user for specific commands if they have preferences
- Suggest adding development tools as the project matures