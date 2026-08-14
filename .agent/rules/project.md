Project: AI Short Video Factory
Category Focus: Educational news (High school, University, College)

Developer:
- Solo developer
- Beginner/intermediate Python
- Windows
- Zero-budget / low-budget
- Prefer simple architecture
- Avoid unnecessary infrastructure
- Every module must be independently testable

Primary goal:
Generate 30-60 second Vietnamese vertical videos about educational news.

Rules:
- Do not introduce database unless necessary
- Do not introduce Docker unless necessary
- Do not introduce Redis/Celery
- Prefer standard library when possible
- Prefer FFmpeg subprocess over heavy video libraries (e.g. avoid MoviePy if possible)
- Keep secrets in .env
- Do not modify unrelated files
- Explain non-trivial dependencies
- Must follow MVP-first approach (Hello Video -> Subtitles -> Full Pipeline)

## Persistent Context

At the beginning of every task:

1. Read `implementation_plan.md`.
2. Read `task.md`.
3. Read `decisions.md`.
4. Inspect the current implementation.
5. Determine the current milestone and its status.
6. Follow the latest applicable decision.
7. Do not revert newer decisions based on older roadmap text.

`implementation_plan.md` = long-term roadmap.

`task.md` = current project state and active work.

`decisions.md` = historical and current decisions that modify or override the original roadmap.

The latest explicit user instruction and latest applicable project decision take precedence over older roadmap details.
