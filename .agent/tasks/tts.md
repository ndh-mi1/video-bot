Task: TTS and Subtitle Module
Goal: Convert text script to voice using Edge TTS, and generate ASS subtitles using Whisper.

Requirements for TTS:
- Use `edge-tts` (Vietnamese voice: e.g., `vi-VN-HoaiMyNeural` or config based).
- Input: Text string.
- Output: Audio file (e.g., `audio.mp3`).

Requirements for Subtitle:
- Input: Audio file generated from TTS.
- Process: Use Whisper (base model) to get segments.
- Output: `.ass` file with styling suitable for vertical short videos (large font, centered, good contrast).
