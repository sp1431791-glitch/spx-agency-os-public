# kb-planner-executor-pattern
Use when: reference for planner executor pattern (copied from our own verified knowledge note roles/knowledge/planner-executor-pattern.md; where it says SKIP, REAL-but-paid or needs keys, that tool is NOT installed and only the idea applies).

# Planner / executor / cheap sub-agent pattern
Source: owner-forwarded reel (Portuguese, about a Claude Code "god mode" setup), 2026-12-02. Concept only. The reel's numbers (about 48% of limit used versus 79% all on the top model) are the creator's own claim and unverified; treat as direction, not proof. Paraphrased.

## Pattern
1. Planner: the strongest model reads the task and writes a short step plan. Used rarely, once per task.
2. Executor: a cheaper, faster model carries out each step from the plan.
3. Mechanical sub-agents (rename files, grep, format, summarize one file, extract fields): pinned to the cheapest model. They need no judgment.
Why it saves: most tokens go into repetitive work. Paying top-model prices for that is waste, so the expensive model only sees the hard decisions.

## Map onto our stack (Rs 0)
- Our router already has tiers: `chat(..., tier='fast')` uses `models_fast`, and `difficulty()` sends easy prompts there. Hard prompts and reasoning words use the full model list, and `effort` sets a reasoning budget.
- Planner = route/difficulty hard, effort 'medium' or 'high'. One call per job, output a numbered plan.
- Executor = default tier, one call per plan step with the plan step plus only the context it needs.
- Mechanical = tier 'fast', effort None. Good for: classify, extract, rewrite short text, JSON formatting.
- Cache already dedupes repeated prompts (12h), which stacks with this.

## Rules that keep it honest
- Free-tier rate limits are the real "limit" here, so count calls, not just tokens. A plan with 10 steps is 11 calls.
- The planner output must be short and structured, or executors lose it.
- Fall through on errors (already done in providers.py). Log which tier answered.
- Do not assume savings. Measure: same job, single-model versus split, compare calls and quality. Not measured yet.

## Not built
No new code from this note. A thin helper `plan_and_run(task)` could wrap the existing `chat()` tiers if he approves it.

## Concrete mapping (providers.json today)
- ovh-anon: planner = gpt-oss-120b (models), mechanical = gpt-oss-20b (models_fast). Same provider, so one key and one rate limit.
- groq llama-3.3-70b-versatile and gemini flash-lite are fallbacks (gemini key was deleted by the owner, so it falls through).
