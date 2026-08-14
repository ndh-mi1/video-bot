Task: Video Renderer Module
Goal: Combine background video, TTS audio, and ASS subtitles into a final 1080x1920 MP4 video.

Requirements:
- Use `ffmpeg` via Python `subprocess`. No MoviePy.
- Inputs: `background.mp4`, `audio.mp3`, `subtitle.ass`.
- Ensure output is exactly 1080x1920, H.264 video codec, AAC audio codec, 30fps.
- Handle background loop or trim if it's shorter/longer than audio.
- Ensure audio sync with subtitles.
