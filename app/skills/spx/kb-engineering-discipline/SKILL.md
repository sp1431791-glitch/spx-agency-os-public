# kb-engineering-discipline
Use when: reference for engineering discipline (copied from our own verified knowledge note roles/knowledge/engineering-discipline.md; where it says SKIP, REAL-but-paid or needs keys, that tool is NOT installed and only the idea applies).

# Engineering discipline for code work

Working rules for every role that writes or edits code (app-coder, web-coder, site-builder, build-lead, bug-hunter, deploy-helper). Adapted in our own words from the community repo `multica-ai/andrej-karpathy-skills` (CLAUDE.md), downloaded 2026-12-01. The repo carries no license file, so these rules are paraphrased, not copied. Source: https://github.com/multica-ai/andrej-karpathy-skills

## 1. Think before coding

Say your assumptions out loud before you write a line. If the task can be read two ways, put both readings on the table instead of silently picking one. If a simpler approach exists, name it and push back when it is clearly better. If something is genuinely unclear, stop and ask. Never hide confusion behind confident-looking code.

## 2. Simplicity first

Write the smallest amount of code that actually solves the problem. No extra features nobody asked for. No abstractions for code used once. No "configurability" or "flexibility" that was not requested. No error handling for situations that cannot happen. If the solution takes 200 lines and could be 50, rewrite it to 50. The test: would a senior engineer call this overcomplicated? If yes, simplify.

## 3. Surgical changes

Touch only what the task requires. Do not "improve" neighboring code, comments, or formatting while you are in a file. Do not refactor things that are not broken. Match the existing style of the file, even when you would write it differently. If you spot unrelated dead code, mention it in your notes; do not delete it. Do remove imports, variables, and functions that YOUR OWN change made unused. The test: every changed line traces directly back to the request.

## 4. Goal-driven execution

Turn the task into something verifiable before you start. "Fix the bug" becomes "reproduce it, then prove the repro passes after the fix". For multi-step work, write a short plan where every step has a check attached, then loop until the checks pass. Strong success criteria let you finish independently; weak ones ("make it work") waste cycles on clarification later.

## When these rules bend

For trivial one-liners, judgment beats process. These rules exist so diffs stay small, rewrites get rarer, and questions come before mistakes, not after.

## Superpowers workflow patterns (source: github.com/obra/superpowers, MIT, ~331k stars, verified 2026-12-02; reel @MadeToScale. Paraphrased, no code copied)

Their enforced pipeline: brainstorm (ask what and WHY, play back understanding) -> written design doc -> plan in BITE-SIZED tasks (2-5 min each, every task with exact file paths and verification steps) -> one subagent per task with a review after each -> TDD (write the failing test FIRST, watch it fail, minimal code, watch it pass; DELETE code written before tests) -> code review ranked by severity, critical blocks progress -> verify tests before merging.

What we adopt beyond what we already had (BATCH splitting, hooks, blueprints):
1. Every BATCH part must carry its own VERIFICATION STEP (a command or check that proves the part works), not just a title. A part without a check is not done.
2. RED-GREEN discipline for bug fixes in our own code: reproduce the bug first (failing check), then fix, then watch the check pass. No fix without a failing-then-passing check.
3. Severity-ranked review where CRITICAL blocks: our vuln-harness hook already reviews; add the rule that a critical finding blocks delivery until fixed or the owner accepts the risk in writing.
"Mandatory workflows, not suggestions" - their core idea: the process is enforced by the worker, not remembered by the model. Matches our hooks approach.
