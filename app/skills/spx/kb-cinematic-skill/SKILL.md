# kb-cinematic-skill
Use when: reference for cinematic skill (copied from our own verified knowledge note roles/knowledge/cinematic-skill.md; where it says SKIP, REAL-but-paid or needs keys, that tool is NOT installed and only the idea applies).

# Cinematic Skill (reel @claude.expert) - verified 2026-12-02
Reel = follow+comment-for-PDF engagement bait (the "PDF" is a DM funnel). The underlying thing is REAL and public, no PDF needed:
- Repo: https://github.com/Moh4696/cinematic-skill - 1,188 stars (GitHub, today), MIT, created 2026-11-09. Agent skill (Claude Code, Codex, Cursor, Gemini CLI). Skill page: https://hostedmcp.org/skills/moh4696/cinematic-film (automated check 79/100, "not verified"; only 5 of 17 scripts were read by that checker; so we read scripts before running anything).
- What it is: narrated documentary/explainer films drawn ENTIRELY by code (Skia in Python), one continuous camera move over photos/maps/cards timed to the narrator's words. Nothing is AI-generated video. Needs Python, skia-python, numpy, pillow, ffmpeg.

## Pipeline pattern worth mining (not the code)
1. Research -> FACT-CHECK GATE before any script (reel shows sources graded verified/fake). Same as our verify-first rule.
2. Script -> beat table (beats.md) that a human APPROVES; linter checks chronology, line length, digits in spoken text.
3. Voice FIRST: scratch TTS to time the film, narration timing.json drives every visual. New voice re-times the whole film automatically.
4. Free-licence images only: Wikimedia Commons fetcher refuses non-free files and writes credits.md. Rights trail built as you go.
5. Honesty rules: AI image may illustrate, never stands as evidence of a real person/event; recreated documents labelled as recreations and quote only real words.
6. Four approval gates; SFX synthesized (nothing to license); captions burned in.

## Fit for us
- Compare with our shot-list manifest: ours plans AI-video shots; theirs times code-drawn visuals to the voice. Complementary: timing.json-from-voice idea fits Kokoro (kokoro-tts.md) + Remotion.
- CPU/RAM: rendering 1440p/4K is memory heavy (skill has separate rules); our 2GB sandbox: 720p only, test first. NOT tried yet.
- Caution: a custom voiceover command runs in the shell unchecked - never plug in someone else's command. Review scripts before running (MIT, but unaudited).
- Agency use: documentary-style explainer reels for local businesses/education clients, free-licence imagery only.
