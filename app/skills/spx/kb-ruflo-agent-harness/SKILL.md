# kb-ruflo-agent-harness
Use when: reference for ruflo agent harness (copied from our own verified knowledge note roles/knowledge/ruflo-agent-harness.md; where it says SKIP, REAL-but-paid or needs keys, that tool is NOT installed and only the idea applies).

# ruflo (ruvnet/ruflo), verified 2 Dec 2026 (reel @anay.tech)
Source: https://github.com/ruvnet/ruflo (MIT, ~82K stars, active). Agent harness/plugin layer for Claude Code and Codex: swarms, memory, MCP server. Install: `npx ruflo@latest init`, or curl|bash (scripts/install.sh, read, not run).
- Installer (392 lines, read): checks node/npm, may `npm install -g @anthropic-ai/claude-code`, installs ruflo via npm/npx, runs `claude mcp add`, `doctor`, `init --yes`. No sudo or rc-file edits seen. Still pulls many npm deps.
- "5x Claude limit": README has no such claim; any saving is routing simple tasks to cheaper models. It does not raise Anthropic's limits. Treat as unverified marketing.
- Fit: needs Claude Code/Codex (paid or limited accounts) and a PC/Node env. Not usable on his Android-only setup; our agency already has its own role system. Idea source only (task routing simple vs hard).
- README promotes the vendor's paid/signup products (ruOS, ruPro). Not installed.
