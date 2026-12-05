# kb-context-rot
Use when: reference for context rot (copied from our own verified knowledge note roles/knowledge/context-rot.md; where it says SKIP, REAL-but-paid or needs keys, that tool is NOT installed and only the idea applies).

# Context rot (concept note)
Source: owner-forwarded explainer reel, 2026-12-02. Concept only, paraphrased; not independently verified here. The effect is widely discussed: language models tend to use information at the start and end of a long prompt better than facts buried in the middle, and quality can drop as the prompt gets longer.

## What we do about it (mostly already true)
- Keep durable facts in files (app/roles/knowledge/, MISSION.md, RATE_CARD.md, learning.jsonl), not in a long chat.
- Work from short, fresh contexts: one task, only the files that task needs, a clear goal at the top and the question or output format at the end.
- providers.py already trims long prompts (CTX_MAX keeps head + tail, drops the middle). That fits this problem, but the trimmed middle is lost, so do not rely on it for anything that matters. Pass the right chunk instead.
- Long job = break into steps, write each result to a file, feed the next step the file, not the whole history (same idea as planner-executor-pattern.md).
- Put must-not-miss rules (budget Rs 0, honest copy, approval-first) at the top of every agent prompt, and repeat the one most relevant rule at the end.
- Summaries of earlier work should be short and checked; a summary can drop a detail.

## Not done
No measurement on our models yet. If it matters for a feature, test: same question with the fact at the start, middle and end of a long prompt, and compare answers.
