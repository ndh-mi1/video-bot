Coding Guidelines:
- Write clean, maintainable Python 3 code.
- Always use type hints.
- Keep functions small and focused on a single responsibility.
- Use meaningful variable and function names.
- Handle exceptions gracefully, especially for API calls (e.g., RSS fetch, TTS).
- Log errors appropriately instead of just printing them.
- Avoid hardcoding values that might change (use config or .env).
- Prefer `subprocess.run` with `check=True` for FFmpeg calls.
- Include unit tests for every module.
