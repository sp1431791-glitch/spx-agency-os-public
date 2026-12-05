# kb-reels-batch-2026-12-02-evening
Use when: reference for reels_batch_2026 12 02_evening (copied from our own verified knowledge note roles/knowledge/reels_batch_2026-12-02_evening.md; where it says SKIP, REAL-but-paid or needs keys, that tool is NOT installed and only the idea applies).

# Reel batch 2026-12-02 evening (8 videos). Sources verified on the live web. Verdicts only, nothing installed, no keys.

1/2 "5 plugins to code like a senior dev" (same reel twice)
- addyosmani/agent-skills (MIT, ~122k stars): lifecycle skills spec, plan, build, test, review, ship; thin vertical slices, verification gates. ADOPT THE IDEA: our VERIFY step and small-slice builds already follow it.
- upstash/context7 (MIT, ~66k stars): fresh library docs for coding agents; free key recommended for rate limits. SKIP (needs a key; official docs via web fetch do the job).
- Graphify-Labs/graphify (Apache-2.0): code to knowledge graph by local AST parsing. SKIP for now (would need an install; revisit if codebase grows).
- 21st-dev/magic-mcp (ISC): UI component search; needs an API key. SKIP.
- usestrix/strix (Apache-2.0): AI pentest agents; needs Docker and an LLM key. SKIP; run only on our own apps if ever. Defensive only.
3 Hachi (OpenGigantic/hachi, Apache-2.0, 37 stars on GitHub today, reel showed 164): local-first personal agent. Reel ends with "comment Hachi" (engagement bait). SKIP.
4 Founder Skill (Jakeschincariol/founder-skill, MIT): 11 Claude skills to test a business idea (board, CFO, consumer panel). Lesson ADOPTED as a rule: simulated buyers are an upper bound; check unit margin per sale; confirm with a real pre-sale before building.
5 rust-anything (erkamyaman/rust-anything, Apache-2.0): record what code does, replay against a rewrite, ship only when outputs match. SKIP the tool. ADOPT the idea: before any refactor of a writer, record cases and replay them.
6 Five security mistakes in vibe-coded apps (@gavani.codes; 3 of 5 readable): (1) limit login attempts, (2) hash passwords with bcrypt or argon2, never store plain, (3) validate on the server, not only in the browser. Items 4 and 5 not readable in the video. ADOPTED into the gym app security checklist.
7 Claude Code setup (@gigao.ia, Portuguese): one planner on the strongest model, small executor agents on a cheaper model, a verify loop (max 2 rounds) before delivery, reusable skills, auto-compact setting. IDEA ONLY: we already split plan, run, verify; keep the 2-round cap.
8 Cinematic scroll product site (@polanaeem.tech, "comment PROMPT" bait): website style reference. Rebuilt in our own code, see the site spec task.
9 /brag-slim skill (@code_baithak, 9:38pm): a single 7.8 KB markdown skill for Claude Code that writes visuals, scores music and renders a showcase video per project. Repo name not readable in the frames, so not verified. SKIP: needs paid Claude Code and a computer. Idea only: a short project showcase video is useful marketing, but we make it with our own render path (Colab step needs his action).
