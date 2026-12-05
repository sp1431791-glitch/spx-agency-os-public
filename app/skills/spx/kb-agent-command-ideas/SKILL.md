# kb-agent-command-ideas
Use when: reference for agent command ideas (copied from our own verified knowledge note roles/knowledge/agent-command-ideas.md; where it says SKIP, REAL-but-paid or needs keys, that tool is NOT installed and only the idea applies).

# Agent command ideas worth having (concepts, not Claude syntax)

Source: owner's reel @DECODE.DANI, 2026-12-01: a map of 25 Claude Code slash commands. Mined for concepts that fit our agency; the Claude-specific syntax and the rest are skipped. Paraphrased.

## New concepts worth adopting

1. HOOKS: code that fires automatically on an agent's action. Example fit: after every code write by web-coder/app-coder, auto-run the vuln-harness pass on the diff instead of waiting for a review task. A hook is a rule the worker enforces, not something the model remembers.
2. BATCH: split one big change into ordered parts, each part lands and verifies before the next starts. Fit: the worker already continues cut-off html; batch extends that to plan-level splitting for large client builds (build-lead decomposes, worker executes in order).
3. BRANCH: try a second approach in parallel, keep the winner. Fit: for design tasks, generate two variants, pick by a checkable rule (rubric or screenshot diff), archive the loser. Cheaper cousin of arena mode (2 rivals, no attack round).

## Already covered (do not duplicate)

- /ultrareview (deep review by many agents) = arena mode (roles/knowledge/arena-mode.md, judge + attack round).
- /loop (repeat a job) = our continuous learning mode / learning loop in worker.py.
- /security-review = vuln-harness.md (find, disprove, report; defensive scope).
- Self-check before finishing = self-refine.md (selective wiring on client-facing and code-review roles).
