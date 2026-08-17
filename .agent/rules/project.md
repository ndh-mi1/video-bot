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
Generate 30-60 second Vietnamese vertical videos about educational news (THPT / university / admissions only).
Do not implement GitHub, weird facts, or other non-education sources unless the user explicitly changes scope.
Do not implement TikTok/YouTube upload APIs, Developer apps, or analytics scraping unless the user explicitly asks.

Operating model (2026-08-18):
- Auto-render 3 times/day at 10:00, 15:00, 20:00 into `output/pending_review/`.
- Human reviews in Web Studio and uploads to TikTok by hand.
- Do not start new product features unless the user reports a real clip bug or gives an explicit task.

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
- Mandatory Visual Rule: Every generated video MUST contain >= 2 images (1 article screenshot snippet + 1 article/web image of the actual entity).
- Accurate Metric Rule: Never parse date/time as numbers; always parse real metrics (scores, %%, money, candidate counts like '326 thí sinh' or 'ba trăm hai mươi sáu') as Layout B.
- Web Studio 0-Token Re-Render Rule: Provide interactive scene editing on Web GUI with 0-token Gemini re-rendering.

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
