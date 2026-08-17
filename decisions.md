# Project Decisions

## 2026-08-14 ? Milestone 1

- Milestone 1 started with static PNG, then upgraded to dynamic video background (`test_background.mp4`).
- Implemented seamless loop pre-processing algorithm (`xfade` 1s crossfade) to prevent stuttering/jumping during video loop.
- Tested Vietnamese voices: `vi-VN-NamMinhNeural` and `vi-VN-HoaiMyNeural` at rate `+12%`.
- Video output standard: 1080x1920, H.264, AAC.

## 2026-08-14 ? Milestone 2 (Subtitle MVP)

- Subtitle Engine: OpenAI Whisper `base` model combined with **Forced Alignment** (`difflib.SequenceMatcher`).
- Original script is the single source of truth for text; Whisper provides word-level timestamps.
- Eliminates 100% Vietnamese speech recognition hallucination/misspelling errors while keeping compute lightweight.
- Subtitle format: ASS format burned-in via FFmpeg `subtitles` filter.
- Subtitle Styling: Font **VT323 (Pixel)**, Size 100, Primary Color **Light Cyan** (`&H00FFFFE0`), Outline Black 8px, Alignment Bottom-Center (MarginV 250).
- Font loaded locally via `fontsdir=.` from `VT323-Regular.ttf`.

## 2026-08-14 ? Milestone 3 (Content Source)

- Focused exclusively on **Educational News** (Tin t?c gi�o d?c THPT / ??i h?c) from 3 major Vietnamese RSS sources: VNExpress, Tu?i Tr?, D�n Tr�.
- HTML cleaning implemented using `BeautifulSoup` to strip tags, images, CDATA.
- Data normalized and stored in `data/candidates.json`.
- Unit test suite implemented at `tests/test_news.py` (4 test cases).

## 2026-08-14 ? Milestone 4 (AI Script Generation)

- LLM Provider: **Google Gemini API** (`gemini-3.5-flash-lite`) via `google-genai` SDK and `python-dotenv`.
- Fact-Checking Constraint: System prompt strictly prohibits adding facts/dates/numbers not in `source_summary`.
- Anti-Plagiarism: Algorithm checks and blocks any consecutive overlap >10 words with `source_summary`.
- Output format: JSON with `hook`, `body`, `ending`, `full_script`, word count (80-130 words ~ 25-45s), `source_summary`, and mandatory `needs_review: true`.
- Deduplication: `data/processed.json` tracks processed candidate IDs.
- Error handling: Try/except with retry up to 2 times, graceful exit when candidates run out.
- Unit test suite implemented at `tests/test_script.py` (7 test cases).
- **Backlog Finding**: Ph�t hi?n 2/3 candidate crawl ???c t? RSS b? tr�ng ch? ?? (kh�c URL/ti�u ?? nh?ng c�ng n�i v? s? ki?n thi l?i t?i Tuy�n Quang). Quy?t ??nh: ??a v�o backlog c?n x�y d?ng th�m module ki?m tra tr�ng l?p ch? ?? (Topic Clustering / Semantic Deduplication) ? Milestone 6/7.

## 2026-08-14 ? Optimization Phase B1 (Audio & Music Mixing)

- Kho nh?c n?n: ?� t?o `assets/music/` ch?a 4 track studio mi?n ph� (Acoustic Carefree, Lofi Beauty Flow, Daily Beetle, Jazz Lounge).
- Track m?c ??nh: `track_carefree_acoustic.mp3` (acoustic ukulele/guitar t??i s�ng, trong tr?o, ph� h?p video tin t?c/h?c ???ng).
- C? ch? tr?n �m thanh: Voice 100% volume, Background Music 10% volume (`amix` filter).
- Hi?u ?ng �m thanh: Fade in 1.0s ? ??u video v� Fade out 1.0s ? cu?i video cho nh?c n?n.
- N�ng c?p ch?t l??ng: Chuy?n ??i to�n b? output audio sang chu?n **Stereo 44.1kHz** (AAC 192kbps).

## 2026-08-14 ? Optimization Phase B2 (Vietnamese Font Rendering Test)

- Script th? nghi?m: Ch?a ??y ?? c�c d?u thanh v� nguy�n �m gh�p ti?ng Vi?t ph?c t?p (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, �, ?...).
- Font hi?n t?i: `VT323` (Pixel Font), Size 100, Light Cyan, Outline ?en 8px.
- Ph??ng �n d? ph�ng: ?� t?i s?n `assets/fonts/NotoSans-Bold.ttf` (ch? k�ch ho?t n?u user x�c nh?n font pixel b? l?i hi?n th? d?u tr�n di ??ng).
- Tr?ng th�i B2: ?ang ch? user m? xem tr?c ti?p tr�n thi?t b? di ??ng ?? ?�nh gi� m?t th??ng.

## 2026-08-14 ? Optimization Phase B3 (Voice Tuning & Variations)

- C?u h�nh ?� ch?t:
  - T?c ?? ??c: **+18%** (nhanh, d?n d?p, phong c�ch short video hi?n ??i).
  - Cao ??: **-5Hz** (gi?ng tr?m, d�y, ?m v� uy t�n).
  - Ng?t ngh?: Ch�n **~300ms** kho?ng ngh? sau c�u Hook ?? t?o ?i?m nh?n k?ch t�nh tr??c khi sang ph?n th�n b�i.

## 2026-08-14 ? Optimization Phase B4 (Hook Intro Animation)

- Thi?t k? hi?u ?ng Hook 3s ??u:
  - T�ch bi?t Style: `HookStyle` k�ch th??c **125px**, m�u **V�ng n?i b?t** (`&H0000FFFF`), vi?n ?en d�y 10px.
  - Animation ASS: Pop-in zoom n?y m??t m� (`\fad(100,100)\t(0,180,\fscx125\fscy125)\t(180,350,\fscx100\fscy100)`).
  - Th?i l??ng: T? ??ng c?n ch?nh theo ?�ng th?i l??ng ph�t �m th?c t? c?a c�u Hook (~3.0 - 3.7s).

## 2026-08-14 ? Optimization Phase B5 (Word-by-word Active Highlight Subtitles)

- Ph??ng ph�p tri?n khai: **Discrete Word-by-Word Active Highlight** (Chu?n CapCut / TikTok hi?n ??i).
- C? ch?: M?i d�ng hi?n th? c?m 3-4 t? ?? ng??i xem d? n?m ng? c?nh. T? ?ang ???c ph�t �m s? ??i sang m�u **V�ng r?c r?** (`\c&H0000FFFF&`), c�c t? c�n l?i trong c?m gi? m�u **Tr?ng** (`\c&H00FFFFFF&`).
- ??ng b?: D?a tr�n word-level timestamps c?a Whisper + Forced Alignment ch�nh x�c ??n t?ng mili-gi�y.

## 2026-08-14 ? Milestone 5 (Full Pipeline Orchestrator ? `main.py`)

- **Single CLI Entrypoint:** T?p trung to�n b? quy tr�nh Crawl ? Candidate ? AI Script ? TTS ? Subtitle ? Audio Mix ? Video Render v�o `main.py`.
- **Concurrency Control:** S? d?ng `PipelineLock` (`.pipeline.lock`) ghi PID v� timestamp ?? ng?n ng?a xung ??t 2 process c�ng ch?y.
- **Atomic Build & Move:** To�n b? qu� tr�nh build di?n ra trong th? m?c t?m `output/.temp_<id>/`. Ch? khi v??t qua `validate_video()` (size > 1MB, duration > 15s, 1080x1920, audio stereo 44.1kHz), th? m?c m?i ???c di chuy?n nguy�n t? sang `output/pending_review/<timestamp>_<id>/`.
- **Transaction-Safe Record:** `data/processed.json` ch? ???c ghi ? b??c cu?i c�ng sau khi ho�n t?t ?�ng g�i. N?u c� l?i, `processed.json` ho�n to�n kh�ng b? ?nh h??ng.
- **Safety Flags:** Ch? ?? `--dry-run` kh�ng render v� kh�ng ghi `processed.json`. Ch? ?? `--candidate-id` v?n ?i qua ki?m ??nh ch?t l??ng `validate_script()`.
- **Timeout Protection:** FFmpeg render timeout 180s, Whisper timeout 120s.
- **Unit Test Suite:** Tri?n khai b? test t? ??ng t?i `tests/test_pipeline.py` (6 test cases).

## 2026-08-14 ? Asset & Audio Refinement

- **Background Video:** C?p nh?t video n?n m?i, lo?i b? ho�n to�n track �m thanh g?c (`-an`), t�i t?o `seamless_test_background.mp4` v?i crossfade loop 1.0s (?? d�i 9.0s).
- **Default Music Track:** Chuy?n ??i nh?c n?n m?c ??nh trong c? `main.py` v� `quick_test.py` sang `assets/music/track_daily_beetle.mp3` (giai ?i?u vui t??i, n?ng ??ng, phong c�ch gi?i th�ch ki?n th?c).

## 2026-08-14 ? Milestone 6 (Review Queue & Web Review Studio)

- **Web GUI Studio:** X�y d?ng giao di?n web Localhost hi?n ??i (`review_server.py` + `web/`) t?i `http://localhost:5000` thay v� giao di?n terminal th� s?.
- **Fact-Checking Side-by-Side:** ??t c?nh nhau b�i b�o g?c (k�m URL) v� k?ch b?n AI (Hook, Body, Ending, word count, estimated duration) ?? solo-dev ki?m tra t�nh ch�nh x�c c?a s? li?u tr??c khi duy?t.
- **Action Flow:**
  - `Approve`: Chuy?n folder t? `output/pending_review/` sang `output/approved/` + c?p nh?t `script.json` (`review_status: approved`, `needs_review: false`, `reviewer_note`).
  - `Reject`: Chuy?n folder t? `output/pending_review/` sang `output/rejected/` + c?p nh?t `script.json` (`review_status: rejected`, `needs_review: false`, `rejection_reason`).
- **HTTP 206 Streaming:** H? tr? Range request header ?? ph�t v� tua video d?c 9:16 m??t m� tr�n Chrome/Edge.
- **One-Click Live Generation:** T�ch h?p endpoint `POST /api/generate` ?? k�ch ho?t `main.py` ch?y ng?m tr?c ti?p t? n�t b?m tr�n web k�m popup theo d�i ti?n tr�nh.
- **Unit Test Suite:** Tri?n khai 5 unit tests t?i `tests/test_review.py` (n�ng t?ng s? test cases c?a d? �n l�n 22 tests pass 100%).

## 2026-08-14 ? Milestone 7 (Daily Automation ? Windows Task Scheduler)

- **Daily Schedule:** M?c ??nh t? ??ng k�ch ho?t v�o **07:00 AM** m?i ng�y.
- **Execution Mechanism:** S? d?ng `schtasks.exe` c?a Windows g?i file runner `run_daily.bat` (ho?c `run_daily.ps1`). Runner t? k�ch ho?t `.venv` v� g?i `python main.py --force-crawl`.
- **Catch-up Safety:** N?u m�y t�nh t?t l�c 07:00 AM, Windows s? ch?y ngay khi ng??i d�ng b?t m�y.
- **Rotated Daily Logging:** Ghi to�n b? nh?t k� phi�n ch?y (timestamp, s? b�i c�o ???c, video render th�nh c�ng/th?t b?i) v�o `logs/daily_runner.log`.
- **CLI & 1-Click Utilities:**
  - `python scheduler.py status / setup / remove / run-now`
  - `setup_scheduler.bat` & `remove_scheduler.bat` ti?n l?i cho ng??i d�ng Windows kh�ng chuy�n terminal.
- **Unit Test Suite:** Tri?n khai 6 unit tests t?i `tests/test_scheduler.py` (n�ng t?ng s? test cases c?a d? �n l�n 28 tests pass 100%).

## 2026-08-15 ? Phase C (Smart Visual Sourcing & Article Evidence Engine)

- **Article Asset Extraction (`asset_extractor.py`):** C�o to�n di?n HTML c?a b�i b�o ngu?n, tr�ch xu?t t?t c? ?ng vi�n ?nh (`og:image`, `twitter:image`, hero image, `<figure>` k�m `<figcaption>`, `<img>` k�m `alt`/`caption`, th? t? v? tr� `position_in_article`).
- **Targeted Screenshot Snippet Engine (`screenshot_engine.py`):** T? ??ng sinh th? b?ng ch?ng b�o ch� (Editorial Snippet Evidence Card) s?c n�t b?ng Pillow, ?�ng khung tr�ch d?n s? li?u/v?n b?n ch�nh th?c k�m Header th??ng hi?u b�o ch� (`?? NGU?N: B�O VNEXPRESS`).
- **Multi-Signal Semantic Scoring (`asset_manager.py`):**
  - Ch?m ?i?m t?ng ?ng vi�n ?nh d?a tr�n 6 ti�u ch�: Semantic Keyword Overlap (35%), Entity Match (30%), Visual Intent Fit (10%), Evidence Value (10%), Position (5%), Visual Quality (10%).
  - L?c b? stopword v� t? ng? r�c trong caption (`h�nh ?nh`, `minh h?a`, `t? li?u`).
  - Ng??ng tuy?n ch?n $\ge 0.65$: Ch? ch�n ?nh khi th?c s? li�n quan ??n n?i dung ?ang n�i.
- **Scene Visual Intent Taxonomy:** Ph�n lo?i 9 intent th? gi�c (`identify_entity`, `show_person`, `show_document`, `show_number`, `show_chart`, `show_event`, `show_source`, `emphasize_claim`, `no_visual_needed`).
- **Review Studio Provenance Transparency:** Web Studio hi?n th? chi ti?t ngu?n g?c ?nh, l� do ch?n, ?? kh?p (%), v� link g?c trong tab Fact-Checking.
- **Unit Test Suite:** M? r?ng l�n **40 unit tests pass 100%** (`tests/test_asset_extractor.py`, `tests/test_screenshot_engine.py`, `tests/test_asset_manager.py`, `tests/test_visual_composer.py`).















 # #   2 0 2 6 - 0 8 - 1 5   -   P h a s e   C . 2   ( V i s u a l   E l e m e n t s   &   R e t r o   P i x e l   R e f i n e m e n t ) 
 
 -   * * R e t r o   P i x e l   A e s t h e t i c : * *   L ?a   c h ?n   p h o n g   c ? c h   8 - b i t   v u ? n g   v ?c   l ? m   c h ?  ?o .   D ? n g   f o n t   V T 3 2 3   c h o   m ?i   T i t l e / S u b t i t l e .   M ? u   n h ?n   d u y   n h ?t   l ?   C y a n   ( # 0 0 F 0 F F ) . 
 -   * * L o ?i   b ?  E m o j i   &   B o   g ? c : * *   C ?m   d ? n g   e m o j i   U n i c o d e   v ?   b o r d e r - r a d i u s   ?  t r ? n h   l ? m   v ?  c o n c e p t   8 - b i t . 
 -   * * L a y o u t   S a f e   Z o n e s : * *   Q u y   h o ?c h   c h ?t   c h ?  t ?a   ?  Y   ?  c ? c   c o m p o n e n t   ( B a d g e ,   H o o k   T i t l e ,   I m a g e ,   S u b t i t l e )   k h ? n g   b a o   g i ?  c h ?m / ?   l ? n   n h a u   d ?   t e x t   c ?   d ? i   i   n ?a . 
 -   * * A n i m a t i o n s : * *   C h ?t   d ? n g   H a r d   C u t s   ( c h u y ?n   c ?n h   k h ? n g   h i ?u   ?n g )   v ?   F a s t   S c a l e   ( 0 . 9   - >   1 . 0   t r o n g   0 . 2 s )   ?  t ?o   ?  n ?y   d ?t   k h o ? t .   L o ?i   b ?  c ? c   c h u y ?n   ?n g   t r ? i / t h ?  c h ?m   c h ?p . 
 
 -   * * V i s u a l   E n g i n e   M i g r a t i o n * * :   R e p l a c e d   t h e   8 - b i t   R e t r o   s t y l e   w i t h   D a r k   G l a s s m o r p h i s m   +   K i n e t i c   T y p o g r a p h y .    i s u a l _ c o m p o s e r . p y   n o w   l e v e r a g e s   P i l l o w   f o r   d y n a m i c   C a r d   r e n d e r i n g   a n d   a d v a n c e d   F F m p e g    i l t e r _ c o m p l e x   f o r   a n i m a t i o n s .   m a i n . p y   i n c o r p o r a t e s   t h i s   n e w   v i s u a l   e n g i n e . 
 
 
- **Part A Fixes (Visual Sync):** Re-wrote screenshot_engine.py using Dark Glassmorphism, Cam->H?ng gradient border, Be Vietnam Pro font, and Text-only headers. Re-aligned isual_composer.py to use Be Vietnam Pro for ASS subtitles.

- **Part B Enhancements:** Added Ken Burns zoompan to all images (1.0 -> 1.05), added split-view layout for Scene A with multiple images, added decorative gradient accent line to Glassmorphism cards, enhanced pacing variety with regex keywords for Layout B, and implemented Glow Peak Moment for the most important data point (Scene B default).

- **Visual Overhaul (Final Polishing):** Deepened background to dark purple-black (8, 5, 18) with brightness 0.6 to contrast against dark glassmorphism cards. Replaced segmented progress bar with 1 continuous 900px gradient bar at y=1860 below subtitles. Enhanced hook typography with gradient text.

- **Per-Article Visual Context & Strict Isolation:** Refactored sset_manager.py to isolate image candidate pool per article URL. Prevented dynamic article downloads from polluting global sset_index.json. Restricted ind_matching_local_asset to strict multi-token Named Entity matching. Enforced clean fallback (
o_visual_needed) over incorrect entity images.

- **Smart Date/Time vs Metric Filtering:** Implemented clean_text_from_dates_and_ordinals() and extract_real_metric_or_stat() to prevent dates (ng�y 15/8, n?m 2026), ordinals (l?n 2, ??t 1), class grades (l?p 12), and document numbers (th�ng t? 15) from being falsely parsed as prominent statistics/Layout B counters.

- **Mandatory 2-Image Guarantee:** Enforced in 
esolve_storyboard_assets() that every output video must contain at least 2 distinct visual assets: 1 Targeted Article Screenshot (Editorial Snippet Evidence Card) + 1 Article/Web Image. Implemented 2-pass resolution to guarantee both assets are always assigned and rendered.

- **Vietnamese Number-Words & Visual Scanner:** Implemented convert_vietnamese_number_words() and updated extract_real_metric_or_stat() to parse number phrases written as words (e.g. 'ba tr?m hai m??i s�u' -> '326') and scan is.value in storyboard scenes, accurately routing scenes with candidate counts or test scores into Layout B.
- **Interactive Scene & Element Editor with 0-Token Re-Renderer:** Built full web studio editor in web/index.html, web/app.js, web/style.css, and 
eview_server.py allowing manual tweaking of scene text, layout switching (HOOK/A/B/C/CTA), stat values/labels, and image URL override, with a 0-token Re-Render button via POST /api/items/<id>/rerender.

- **Custom Image Override & Stat Element Isolation:** Enforced that user-specified image URLs/paths are marked with `source_type: user_custom` and never overwritten by auto-selection algorithms. Prohibited `resolve_storyboard_assets` from attaching image paths to `stat` elements in Layout B. Added article URL image extraction fallback in Web Studio re-render.

- **Phase C.4 Polish & Resilience:** Fixed critical import bug (get_ranked_candidates_for_scene) causing re-render failure. Added fallback logic in Web UI candidate parsing to prioritize direct image paths and user overrides. Added cat_text handling for hook generation in Re-render pipeline.

## 2026-08-16 ? Render optimization (code) + design.md (?� duy?t)

### T?i ?u code (?� �p d?ng)

- **Easing:** Rise-in 0.3s cubic ease-out + sink-out 0.2s cubic ease-in.
- **Ken Burns:** scale+crop theo th?i gian su?t scene (b? zoompan d=1).
- **Card sizing:** Wrap theo pixel, CARD_MAX_W=940; CTA 1 PNG; Layout B kh�ng clone 60 frame.
- **Layout routing:** generate_visual_storyboard g?i detect_scene_layout; kh�ng b?a Layout E/D.
- **Filter graph:** B? flash tr?ng; progress bar Y=1710.
- **Tool:** check_design_compliance.py.

### S?a design.md ?� ???c duy?t (user 2026-08-16: duy?t h?t)

- Hook: ?nh tu? ch?n d??i card, max_h=420, m�p d??i ? Y=1400. ?nh h??ng: HOOK khi enable_image.
- Layout A: ?nh max_h=640 (v�ng Y=300-940), caption Y=1150-1400. ?nh h??ng: ki?u A.
- Layout B: s? li?u Y=360-780, label Y=800-950. ?nh h??ng: B v� Peak glow.
- Kh�ng ??i font family, kh�ng ??i c?p gradient Cam?H?ng.

## 2026-08-16/17 � Script length, web images, Gemini AFC

- **?? d�i k?ch b?n:** Prompt y�u c?u 140�220 t? (~45�60 gi�y n�i), 5�7 c?nh, `card_text`, `asset_query` ki?u Wikipedia. Validate 130�240 t?. ??c l??ng th?i l??ng ~4 t?/gi�y (TTS +18%). Temperature 0.45. Kh�ng n?i fact-check / anti-plagiarism 10 t?.
- **?nh m?ng:** Kh�ng l?y 4 t? ??u ti�u ??. ?u ti�n Olympic / chuy�n / ??i h?c. Wikipedia vi ? en ? Commons, ch?m ?i?m ti�u ??, b? SVG/icon/trang ??nh h??ng. `query_web_image` t? ch?i th?c th? generic. Kh�ng th�m dependency `requests`.
- **Gemini SDK:** Kh�ng d�ng `Models.generate_content` khi c� config (SDK b?t AFC v� c?nh b�o). D�ng `client.chats.create` + `chat.send_message`, `AutomaticFunctionCallingConfig(disable=True)`. Web Studio l?c d�ng AFC kh?i toast l?i (`extract_pipeline_error`).
- **Kh�ng** ??ng `design.md`. **Kh�ng** b?t ??u Milestone 8.

## 2026-08-17 � Ch? k�nh gi�o d?c, b? Multi-source

- User ch?t: m?t k�nh tin gi�o d?c (THPT / ??i h?c / tuy?n sinh). Kh�ng l�m GitHub Trending, chuy?n l?, hay ngu?n ngo�i gi�o d?c.
- Milestone 8 trong implementation_plan.md **kh�ng th?c hi?n**. Agent kh�ng ?? xu?t / kh�ng code multi-source tr? khi user ??i ph?m vi b?ng l?i r� r�ng.
- Vi?c ti?p theo ch? xoay quanh ch?t l??ng video gi�o d?c, Studio, crawl RSS gi�o d?c, prompt/layout � kh�ng m? category m?i.

## 2026-08-17 � Ch?t phi�n: branding, RSS, l?ch 7h, ch? M9

- K�nh: TikTok **B?n Tin Gi�o D?c** `@bantingiaoduc.ai`. Header chip B?N TIN GI�O D?C, footer handle, tem ng�y/gi? + t�n b�o g�c tr�n ph?i. ?nh kh�ng Ken Burns; n?n still loop.
- RSS gi�o d?c m? r?ng (Thanh Ni�n, Vietnamnet, Ti?n Phong, NLD, Giaoduc.net, c?ng 3 ngu?n c?).
- Task `AIVideoFactory_Daily` 07:00: XML cho ph�p pin, WakeToRun, StartWhenAvailable; runner g?i `.venv\Scripts\python.exe main.py --force-crawl`.
- M9 Analytics: kh�ng l�m cho ??n khi c� kho?ng 5 clip ?� ??ng v� user y�u c?u. Kh�ng auto-post.
## 2026-08-17 — Phase C.8: Layout Director, retry script, giới hạn lặp ảnh

- **Layout Director:** layout_director.py — Gemini gợi ý layout + card text; không sửa lời nói TTS. Tích hợp main.py bước 3b; --skip-layout-director để tắt.
- **Retry kịch bản:** generate_script_with_validation() — retry khi quá ngắn/dài/copy (tối đa 2 lần sửa).
- **Lặp ảnh:** AssetUsageTracker (MAX_ASSET_REUSE=2) — cùng file/URL tối đa 2 lần/video.
- **Ảnh bắt buộc:** enforce_image_policy() khi Gemini tắt enable_image quá nhiều.
- **Dev:** compare_layout_modes.py so sánh Code vs Gemini layout (cùng TTS).

## 2026-08-17 — Caption đăng tải + Layout F/G

- Gemini sinh `post_caption` + `hashtags` cùng kịch bản; `normalize_post_meta()` bù nếu thiếu. Web Studio hiện khối Caption + Copy (không tốn token khi re-render).
- Layout F: timeline 2–4 bước (`steps_data`). Layout G: danh sách pill (`list_data`). Routing sau B, trước A/C. Thiếu slot thì fallback C.

## 2026-08-17 — Layout H / I / J

- Layout H: ranking/podium (`rank_data {value, label, sub}`) — TOP N, hạng N, huy chương, thủ khoa. Route trước B để không nuốt thành số khổng lồ.
- Layout I: chip lưu ý (`note_data {badge, text}`) — chưa chốt / cần nhớ.
- Layout J: địa danh (`place_data {place, fact}`) + ảnh nếu có.
- Routing: HOOK → CTA → E → D → H → B → F → G → I → J → A → C. H/I tắt ảnh; J bật ảnh.

## 2026-08-18 — Bỏ M9 Analytics (không điền tay)

- User không chấp nhận điền view/like bằng tay. Muốn tự động hóa hoàn toàn.
- TikTok chưa cho app nhỏ kéo analytics (cần audit). Cào trang = không làm.
- **Milestone 9 SKIPPED** cho đến khi có API chính thức.
- Cũng không làm auto-post TikTok ở bước này (cùng rào API).
- Việc tiếp theo: tự động hóa phần còn lại **trong máy** (thông báo khi clip xong + gói file video/caption sẵn), không phụ thuộc TikTok.

## 2026-08-18 — Bỏ tích hợp TikTok API (draft/upload)

- User dừng tạo app TikTok for Developers (ToS/Privacy/audit/demo quá nặng so với kênh 1 người).
- Không làm Login Kit, không `video.upload` inbox, không Direct Post.
- Đăng clip: kéo file từ Studio / `approved/` lên TikTok bằng tay như hiện tại.

## 2026-08-18 — Auto render 3 khung giờ, tự duyệt tự up

- User chốt: **không** auto-upload TikTok. Pipeline chỉ render vào `pending_review`; người duyệt trên Web Studio rồi đăng tay.
- Lịch Windows Task `AIVideoFactory_Daily`: đổi từ 1 mốc 07:00 sang **3 mốc 10:00, 15:00, 20:00** (mỗi lần 1 video, `--force-crawl`).
- `--time` nhận một giờ hoặc nhiều giờ cách nhau bởi dấu phẩy. `IgnoreNew`: nếu job trước còn chạy thì lần sau bị bỏ.

## 2026-08-18 — Kết phiên: đóng feature, chuyển vận hành

- Pipeline **READY**. Không mở M8, M9, Giai đoạn 16 (auto-upload), không TikTok Developers.
- Đã xóa `docs/terms.html` và `docs/privacy.html` — chỉ viết cho form app TikTok đã bỏ; không còn chỗ nào trong code trỏ tới.
- Việc tiếp theo là **vận hành**: lịch 10/15/20 render → Studio duyệt → đăng tay. Agent không tự thêm tính năng trừ khi user nêu lỗi clip thật hoặc yêu cầu rõ.

