AI Short Video Factory — Plan Chi Tiết Cuối Cùng
0. Mục tiêu thật của project
Không phải:
"Xây một hệ thống AI tự động đăng TikTok."
Mà là:
Xây một local content factory tạo được 1 video Shorts/TikTok hoàn chỉnh trong một command, có người duyệt trước khi đăng.

Pipeline MVP
SOURCE
  ↓
CONTENT NORMALIZATION
  ↓
FACT CHECK / CLEAN
  ↓
SCRIPT
  ↓
TTS
  ↓
SUBTITLE
  ↓
BACKGROUND
  ↓
VIDEO RENDER
  ↓
QUALITY CHECK
  ↓
PENDING REVIEW
  ↓
MANUAL POST

Sau khi chạy ổn mới:
SCHEDULER
    ↓
AUTO GENERATE
    ↓
REVIEW QUEUE
    ↓
UPLOAD API

Mục tiêu ban đầu
• 30–60 giây
• 9:16, 1080×1920
• 1–3 video/ngày
• chạy local
• ngân sách gần 0
• không cần database
• không cần Docker
• không cần Redis
• không cần Celery
• không cần cloud server
• không auto-post ở MVP

Đây đúng kiểu Zero-Budget Solo Dev.
________________________________________
NGUYÊN TẮC TỐI THƯỢNG: MVP TRƯỚC, KIẾN TRÚC SAU
Đây là nguyên tắc bao trùm toàn bộ plan, đặt lên trên mọi giai đoạn kỹ thuật bên dưới:
Không xây abstraction cho thứ chưa biết có cần không. Kiến trúc module hóa (Giai đoạn 0.2 trở đi) là đích đến đúng đắn về lâu dài, nhưng đích đến đầu tiên phải là 1 video thật, chạy được, xem không thấy chối, bằng con đường ngắn nhất có thể — kể cả nếu con đường đó là 1 file Python hardcode mọi thứ.
Cách áp dụng nguyên tắc này vào plan bên dưới:
• Giai đoạn 0 (mới) — validate ý tưởng bằng tay, không code, làm trước tất cả
• Milestone 1 (Hello Video) ở Giai đoạn 15 — nên làm trước, bằng 1 file quick_test.py hardcode toàn bộ (1 nguồn cố định, 1 giọng cố định, 1 background cố định), chạy ra được 1 video hoàn chỉnh, trước khi dựng đủ cấu trúc thư mục app/sources/, app/content/, .agent/rules/ v.v.
• Sau khi Milestone 1–2 chạy được bằng đường tắt, mới quay lại dựng kiến trúc đầy đủ ở Giai đoạn 0.2–0.3 để refactor — lúc này việc tách module sẽ dựa trên vấn đề thật đã gặp phải (ví dụ: cần thử 2 giọng TTS khác nhau → mới đáng tách tts.py thành interface), thay vì đoán trước.
• Mọi "❌ Đừng làm ngay" ở Giai đoạn 17 áp dụng nghiêm ngặt hơn nữa trong giai đoạn MVP: kể cả cấu trúc .agent/, data/jobs/, tests/ đầy đủ cũng nên hoãn đến sau khi có video đầu tiên.
Giữ nguyên toàn bộ phần kỹ thuật bên dưới làm bản đồ dài hạn — chỉ đừng đi bản đồ theo đúng thứ tự đánh số nếu điều đó khiến bạn mất 2 tuần chưa có video nào.
________________________________________
GIAI ĐOẠN 0 — VALIDATE Ý TƯỞNG (làm TRƯỚC khi viết bất kỳ dòng code nào, 2–3 ngày)
Đây là bước rẻ nhất để tránh lãng phí công sức xây cả hệ thống cho nội dung không ai xem.
• [ ] Tự tay làm 3–5 video (Capcut/editor bất kỳ, không cần code, không cần AI) theo đúng 3 chủ đề dự định: tin tức, GitHub, chuyện lạ
• [ ] Đăng thử lên 1 nền tảng, theo dõi retention/view sau 48h
• [ ] Xác định chủ đề nào có tín hiệu tốt nhất → ưu tiên build source đó trước, không làm cả 3 nguồn song song ngay từ đầu
• [ ] Ghi lại: hook nào giữ chân người xem, độ dài nào hợp lý, tông giọng nào phù hợp — dữ liệu này sẽ đi thẳng vào prompt viết script ở Giai đoạn 3
Definition of Done: Biết được ít nhất 1 chủ đề đáng để đầu tư build pipeline, và có 1-2 ví dụ hook/kịch bản thực tế để làm mẫu cho AI sau này.
________________________________________
GIAI ĐOẠN 0.1 — SETUP PROJECT (Environment)
Vì dev trên Windows nên setup theo Windows trước, không theo Mac/Linux.
Cài:
• Python
• Git
• FFmpeg
• Antigravity
Tạo:
video-bot/
Tạo virtual environment:
python -m venv .venv
Activate:
.venv\Scripts\activate
Kiểm tra:
python --version
ffmpeg -version
git --version
________________________________________
GIAI ĐOẠN 0.2 — CẤU TRÚC PROJECT ĐÍCH (đích đến, không phải điểm bắt đầu)
Lưu ý theo nguyên tắc MVP-trước: cấu trúc dưới đây là nơi project sẽ đi tới sau khi Milestone 1–2 (xem Giai đoạn 15) đã chạy được bằng 1 file hardcode. Đừng dựng toàn bộ cây thư mục này trước khi có video đầu tiên — nó sẽ trở thành lý do trì hoãn.
6 file phẳng (crawl.py, script_gen.py, tts.py, subtitle.py, video.py, main.py) chạy được, nhưng về sau sẽ thành một đống file khó maintain. Cấu trúc dễ hiểu và mở rộng hơn:
video-bot/
│
├── app/
│   ├── __init__.py
│   │
│   ├── sources/
│   │   ├── __init__.py
│   │   ├── news.py
│   │   ├── github.py
│   │   └── weird.py
│   │
│   ├── content/
│   │   ├── __init__.py
│   │   ├── normalize.py
│   │   ├── script.py
│   │   └── validator.py
│   │
│   ├── audio/
│   │   ├── __init__.py
│   │   ├── tts.py
│   │   └── subtitle.py
│   │
│   ├── video/
│   │   ├── __init__.py
│   │   ├── background.py
│   │   ├── renderer.py
│   │   └── audio_mix.py
│   │
│   ├── pipeline/
│   │   ├── __init__.py
│   │   └── runner.py
│   │
│   └── utils/
│       ├── logger.py
│       ├── files.py
│       └── config.py
│
├── assets/
│   ├── backgrounds/
│   ├── music/
│   ├── fonts/
│   └── templates/
│
├── data/
│   ├── cache/
│   ├── processed.json
│   └── candidates.json
│
├── output/
│   ├── draft/
│   ├── approved/
│   └── failed/
│
├── tests/
│
├── .env
├── .env.example
├── .gitignore
├── requirements.txt
├── README.md
└── main.py
Điểm quan trọng: main.py không chứa business logic. Nó chỉ gọi pipeline.
________________________________________
GIAI ĐOẠN 1 — THIẾT KẾ AGENT TRƯỚC KHI CODE
Dùng Antigravity thì đừng chỉ nói "Viết crawl.py." Hãy để project có context cho agent.
Antigravity hỗ trợ custom agents, subagents và Agent Manager, nên rất hợp để tách vai trò coding/review/test thay vì dồn tất cả vào một agent.
Tạo:
.agent/
├── rules/
│   ├── project.md
│   ├── coding.md
│   └── security.md
│
├── tasks/
│   ├── source.md
│   ├── script.md
│   ├── tts.md
│   ├── renderer.md
│   └── pipeline.md
│
└── agents/
    ├── builder.md
    ├── reviewer.md
    └── tester.md
project.md — ghi cho Agent biết
Project: AI Short Video Factory

Developer:
- Solo developer
- Beginner/intermediate Python
- Windows
- Zero-budget / low-budget
- Prefer simple architecture
- Avoid unnecessary infrastructure
- Every module must be independently testable

Primary goal:
Generate 30-60 second Vietnamese vertical videos.

Rules:
- Do not introduce database unless necessary
- Do not introduce Docker unless necessary
- Do not introduce Redis/Celery
- Prefer standard library when possible
- Prefer FFmpeg subprocess over heavy video libraries
- Keep secrets in .env
- Do not modify unrelated files
- Explain non-trivial dependencies
Đây là thứ sẽ khiến Antigravity "biết bạn" thay vì chỉ code theo yêu cầu rời rạc.
________________________________________
GIAI ĐOẠN 2 — SOURCE SYSTEM
Không làm 3 nguồn cùng lúc — chỉ làm nguồn đã có tín hiệu tốt nhất từ Giai đoạn 0 trước.
Source 1 — News
Dùng RSS trước. Ví dụ: VNExpress, Tuổi Trẻ, Dân Trí, BBC, Reuters, The Guardian...
Không scrape lung tung ngay từ đầu.
Function:
fetch_news()
Output chuẩn:
{
    "id": "...",
    "title": "...",
    "summary": "...",
    "url": "...",
    "source": "...",
    "published_at": "..."
}
Source 2 — GitHub
Đổi tên thành github_trending.py và logic thành:
• recent repos
• stars
• stars growth nếu lấy được
• forks
• language
Không gọi nó là "Trending" nếu API không thực sự cung cấp trending — mục tiêu của module là tìm repo đang nổi lên gần đây.
Source 3 — Chuyện lạ
Không dùng Reddit làm dependency bắt buộc. Thay bằng architecture:
weird/
├── wikipedia.py
├── rss.py
└── fallback.py
Tức là source có thể thay đổi:
get_weird_facts()
không quan tâm dữ liệu đến từ đâu. Reddit có thể trở thành adapter phụ sau này; hiện Reddit Data API có giới hạn và yêu cầu authentication/OAuth nên không đáng để trở thành dependency đầu tiên của MVP.
________________________________________
GIAI ĐOẠN 3 — CONTENT ENGINE
Đây mới là "não" của hệ thống. Không đơn giản là "lấy article → Claude viết 100–150 từ" — cần 3 bước:
RAW CONTENT
      ↓
NORMALIZE
      ↓
SCRIPT GENERATION
      ↓
VALIDATION
Normalize
normalize_item(item)
Loại bỏ: HTML, tracking params, duplicate text, quá dài, metadata rác.
Script generation
Không hard-code "Claude Haiku" thành dependency kiến trúc. Phải tạo abstraction:
generate_script(...)
để sau này model có thể là Claude, Gemini, OpenAI, hay local model — không phải sửa toàn pipeline.
(Lưu ý theo nguyên tắc MVP-trước: abstraction này chỉ đáng làm SAU khi đã có nhu cầu thật đổi provider. Ở bản MVP đầu tiên, hardcode thẳng Claude Haiku là hợp lý.)
Format script
Không chỉ yêu cầu "100–150 từ" — nên output structured:
{
  "hook": "...",
  "body": "...",
  "ending": "...",
  "full_script": "...",
  "source_url": "...",
  "category": "news"
}
Sau đó validator kiểm: duration estimate, word count, no source copying, has hook, has ending, no empty sections.
________________________________________
GIAI ĐOẠN 4 — FACT CHECK / FLAG FOR REVIEW
(Gọi đúng bản chất: bước này chưa phải fact-check thật, chỉ là gắn nhãn cần người duyệt — tránh hiểu nhầm có logic kiểm tra tự động phức tạp.)
Đặc biệt với tin tức:
SOURCE
 ↓
SCRIPT
 ↓
FLAG FOR REVIEW
 ↓
HUMAN REVIEW
Không cho AI tự sáng tác số liệu, tên người, ngày tháng.
Tạo:
validate_claims()
MVP không cần hệ thống fact-check AI phức tạp. Chỉ cần giữ lại source_title, source_url, source_date, script, và gắn flag NEEDS_REVIEW cho tin tức.
________________________________________
GIAI ĐOẠN 5 — TTS
Giữ edge-tts vì hợp với ngân sách.
Interface:
text_to_speech(
    text,
    output_path,
    voice
)
Config phải đưa vào config.py, ví dụ:
TTS_VOICE = "vi-VN-HoaiMyNeural"
không hard-code trong function.
________________________________________
GIAI ĐOẠN 6 — SUBTITLE
Đừng làm kiểu: audio → Whisper → câu → đem thẳng vào video.
Pipeline đúng:
audio
 ↓
Whisper
 ↓
segments
 ↓
subtitle formatter
 ↓
.ass
 ↓
FFmpeg
Tạo .ass thay vì .srt nếu muốn subtitle đẹp — vì video kiểu TikTok/Shorts cần: font, size, stroke, position, alignment, highlight. .ass tiện hơn nhiều.
Whisper hỗ trợ nhiều model multilingual, và bản "base" có yêu cầu bộ nhớ tương đối thấp; dùng base cho MVP là hợp lý, sau đó benchmark mới quyết định có nâng lên small/turbo hay không.
________________________________________
GIAI ĐOẠN 7 — BACKGROUND SYSTEM
Level 1 — Local background library
assets/backgrounds/
├── pixel/
├── city/
├── nature/
├── space/
├── room/
└── abstract/
Nếu đã có sẵn workflow làm pixel-art seamless loop, đây là lợi thế lớn: có thể xây một kho background tái sử dụng, không phụ thuộc API mỗi lần render.
Background metadata:
{
  "file": "tokyo_night_01.mp4",
  "tags": ["tokyo", "city", "night", "technology"],
  "duration": 12,
  "loopable": true
}
Sau đó:
select_background(tags)
Level 2 — Pexels fallback
Chỉ khi local library không có background phù hợp mới gọi Pexels API.
Pexels hiện mặc định giới hạn khoảng 200 request/giờ và 20.000 request/tháng, nên cache/local reuse là thiết kế tốt hơn nhiều cho project quy mô nhỏ.
________________________________________
GIAI ĐOẠN 8 — VIDEO ENGINE
Không cần MoviePy. Chỉ Python + FFmpeg.
Pipeline:
background
+
voice
+
music
+
subtitle
+
title
+
branding
      ↓
FFmpeg
      ↓
MP4
Output: H.264, 1080x1920, 30fps, AAC.
Audio
Tạo 2 track: VOICE và MUSIC. Mix:
• voice = 100%
• music = 8–15%
Có fade in / fade out. Tránh sound design quá dồn dập — âm thanh phải tạo cảm giác nhẹ, không phá loop (đúng vấn đề thường gặp khi làm seamless loop).
________________________________________
GIAI ĐOẠN 9 — VIDEO QUALITY CHECK
Đừng coi "FFmpeg exit code = 0" là video đạt. Phải có:
validate_video()
Check:
• file exists
• duration > 0
• width = 1080
• height = 1920
• video codec = h264
• audio exists
• audio codec = aac
• fps valid
Có thể dùng ffprobe để kiểm tra.
________________________________________
GIAI ĐOẠN 10 — PIPELINE ORCHESTRATOR
main.py chỉ làm:
1. Select source
2. Fetch candidate
3. Deduplicate
4. Normalize
5. Generate script
6. Validate script
7. TTS
8. Subtitle
9. Select background
10. Render
11. Validate video
12. Move to review queue
Ví dụ:
output/
└── pending_review/
    └── 2026-08-14_github_ai_repo_001.mp4
Không đăng.
________________________________________
GIAI ĐOẠN 11 — STATE MACHINE
Mỗi video có trạng thái:
FOUND
 ↓
SCRIPTED
 ↓
AUDIO_DONE
 ↓
VIDEO_DONE
 ↓
REVIEW
 ↓
APPROVED
 ↓
PUBLISHED
Nếu lỗi: FAILED, kèm reason:
{
  "status": "FAILED",
  "step": "subtitle",
  "error": "Whisper failed"
}
Như vậy không phải chạy lại toàn pipeline chỉ vì subtitle fail.
________________________________________
GIAI ĐOẠN 12 — LOGGING
Không dùng log.txt duy nhất. Dùng:
logs/
├── app.log
└── errors.log
Và metadata trong data/jobs/:
{
  "job_id": "20260814_010233",
  "source": "github",
  "item_id": "...",
  "status": "VIDEO_DONE",
  "duration": 52,
  "created_at": "...",
  "model": "...",
  "tts_voice": "...",
  "background": "space_03.mp4"
}
Sau này debug cực dễ.
Bổ sung: ghi thêm token usage của Claude API vào job metadata (số token/lần gọi) để cộng dồn theo tuần, tránh vượt ngân sách dự kiến (~$0–10/tháng).
________________________________________
GIAI ĐOẠN 13 — TESTING
Chạy 3 lần liên tiếp là chưa đủ. Mỗi module có test:
tests/
├── test_news.py
├── test_github.py
├── test_script.py
├── test_tts.py
├── test_subtitle.py
├── test_renderer.py
└── test_pipeline.py
Không cần test quá hàn lâm, chỉ cần:
• Unit test: input → output đúng format
• Integration test: script → TTS → subtitle
• E2E test: source → final mp4
________________________________________
GIAI ĐOẠN 14 — ANTIGRAVITY WORKFLOW
Không bảo Antigravity "Build toàn bộ project." Mà đi kiểu:
Agent 1 — Architect
        ↓
Agent 2 — Builder
        ↓
Agent 3 — Tester
        ↓
Agent 4 — Reviewer
Antigravity hiện hỗ trợ subagents và quản lý agent/background execution nên cách chia này phù hợp với chính khả năng của nó.
• Architect: chỉ analyze, design, write implementation plan — không sửa code
• Builder: implement, run tests
• Tester: break it, find bugs
• Reviewer: review architecture, security, simplicity
Cách này giúp AI agent làm phần code nhưng vẫn có một "mentor/reviewer" đứng ngoài để giữ scope không phình to.
________________________________________
GIAI ĐOẠN 15 — MILESTONE THỰC TẾ
Không chốt timeline kiểu "ngày 1, ngày 2 chắc chắn xong" vì đây là solo dev vừa học vừa build. Definition of Done quan trọng hơn số ngày.
Áp dụng nguyên tắc MVP-trước: Milestone 1 và 2 dưới đây nên được làm bằng đường tắt — 1 file quick_test.py hardcode toàn bộ (không cần cấu trúc app/ đầy đủ ở Giai đoạn 0.2) — trước khi quay lại dựng kiến trúc module. Mục tiêu là có video thật trong tay càng sớm càng tốt.
Milestone 1 — Hello Video
text
 ↓
TTS
 ↓
background
 ↓
FFmpeg
 ↓
mp4
Done khi tạo được 1 video.
Milestone 2 — Subtitle
text
 ↓
TTS
 ↓
Whisper
 ↓
ASS
 ↓
FFmpeg
Done khi subtitle sync.
Milestone 3 — Content Source
RSS
 ↓
candidate JSON
Done khi crawl được dữ liệu sạch.
Milestone 4 — AI Script
candidate
 ↓
LLM
 ↓
structured script
Done khi 10 input liên tiếp cho output hợp lệ.
Milestone 5 — Full Pipeline
RSS
 ↓
script
 ↓
TTS
 ↓
subtitle
 ↓
background
 ↓
render
Done khi python main.py → tạo được video.
(Đây là điểm nên quay lại refactor sang kiến trúc module ở Giai đoạn 0.2, nếu chưa làm.)
Milestone 6 — Review Queue
generated/
     ↓
pending_review/
     ↓
approved/
Done khi có thể xem và approve bằng tay.
Milestone 7 — Daily Automation
Windows Task Scheduler:
07:00
↓
generate
↓
pending_review
Không upload. Done khi chạy ổn định vài ngày.
Milestone 8 — Multi-source
Chỉ sau khi source đầu tiên ổn: news, github, weird.
**OVERRIDE 2026-08-17:** User chỉ vận hành kênh giáo dục. Milestone 8 bị bỏ; không implement GitHub/weird.
Milestone 9 — Analytics
Tạo CSV:
video_id, category, topic, hook, duration, views, likes, comments, shares, retention
Đăng tay và điền số. Đây mới là lúc bắt đầu tối ưu content, chứ không phải tối ưu code.
________________________________________
GIAI ĐOẠN 16 — AUTO UPLOAD (để cuối cùng)
Thứ tự:
Manual upload
      ↓
Semi-auto
      ↓
API upload
TikTok hiện có cả Direct Post và Upload API, nhưng Direct Post yêu cầu app/scopes/authorization và client chưa audit bị hạn chế visibility; do đó đừng lấy auto-post làm milestone MVP.
YouTube cũng có ràng buộc audit đối với project upload chưa xác minh, nên auto-publish không phải chỉ là "viết upload.py là xong".
Thiết kế sau này:
approved/
    ↓
publisher/
    ↓
TikTok / YouTube
Mỗi platform là adapter riêng:
publishers/
├── youtube.py
├── tiktok.py
└── base.py
________________________________________
GIAI ĐOẠN 17 — ĐỪNG LÀM NGAY
Chưa cần:
• ❌ Supabase
• ❌ PostgreSQL
• ❌ Redis
• ❌ Celery
• ❌ Docker
• ❌ Kubernetes
• ❌ Web dashboard
• ❌ Authentication
• ❌ Cloud deployment
• ❌ queue system
• ❌ microservices
• ❌ auto-publish
• ❌ AI video generation
Đây là video factory local, không phải hệ thống production quy mô lớn. Nếu có xu hướng build project khá lớn thì với project này phải cố tình ép scope nhỏ, kể cả khi điều đó có nghĩa là trì hoãn cấu trúc .agent/ và app/ module đầy đủ cho đến sau Milestone 5.
________________________________________
KIẾN TRÚC CUỐI CÙNG
                    ┌──────────────┐
                    │    SOURCES   │
                    │              │
                    │ News / GitHub│
                    │ Weird Facts  │
                    └──────┬───────┘
                           │
                           ▼
                  ┌─────────────────┐
                  │ CONTENT ENGINE  │
                  │                 │
                  │ Normalize       │
                  │ Deduplicate     │
                  │ Script          │
                  │ Validation      │
                  └────────┬────────┘
                           │
                           ▼
                  ┌─────────────────┐
                  │ AUDIO ENGINE    │
                  │                 │
                  │ Edge TTS        │
                  │ Whisper         │
                  │ ASS subtitles   │
                  └────────┬────────┘
                           │
                           ▼
                  ┌─────────────────┐
                  │ VIDEO ENGINE    │
                  │                 │
                  │ Background      │
                  │ Music           │
                  │ FFmpeg          │
                  │ Branding        │
                  └────────┬────────┘
                           │
                           ▼
                  ┌─────────────────┐
                  │ QUALITY CHECK   │
                  └────────┬────────┘
                           │
                           ▼
                 ┌──────────────────┐
                 │  PENDING REVIEW  │
                 └────────┬─────────┘
                          │
                    HUMAN APPROVAL
                          │
                          ▼
                 ┌──────────────────┐
                 │ MANUAL PUBLISH   │
                 └────────┬─────────┘
                          │
                          ▼
                 ┌──────────────────┐
                 │    ANALYTICS     │
                 └──────────────────┘
Definition of Done thật sự
Không phải "Có code." Mà là:
Gõ một command → 5–10 phút sau có một video 30–60 giây hoàn chỉnh nằm trong pending_review/, mở lên xem được, subtitle sync, giọng rõ, background hợp chủ đề, metadata đầy đủ và không cần sửa code bằng tay.
Đến mức đó mới đáng gọi là MVP thành công.
Sau đó mới tối ưu: quality → speed → cost → automation → publishing → scale — chứ không phải ngược lại.
