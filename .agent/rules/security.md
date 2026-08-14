Security Rules:
- NEVER commit `.env` files, API keys, or credentials to Git. Always use `.gitignore`.
- Keep API tokens (e.g., LLM APIs, external APIs) in environment variables.
- Be careful when parsing external RSS feeds or data to prevent injection or malicious inputs.
- Only execute trusted subprocess commands. Validate paths and arguments passed to FFmpeg to avoid command injection.
- Filter out sensitive, violent, or NSFW content from the source data before passing it to LLM for script generation.
