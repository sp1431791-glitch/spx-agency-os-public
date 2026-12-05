# kb-self-refine
Use when: reference for self refine (copied from our own verified knowledge note roles/knowledge/self-refine.md; where it says SKIP, REAL-but-paid or needs keys, that tool is NOT installed and only the idea applies).

# Self-Refine: draft, critique, revise

Pattern from the paper "Self-Refine: Iterative Refinement with Self-Feedback" (Madaan et al., 2023), shared by the owner via reel @BUILD.UNFILTERED, received 2026-12-01. Paper: https://arxiv.org/abs/2303.17651

## The pattern

1. Produce the draft.
2. Rate your own draft out of 10, strictly. List the 3 biggest weaknesses, concretely.
3. Rewrite to a 9.5, fixing exactly those weaknesses.
4. Stop after one or two passes; more loops add cost, not quality.

## When the agency uses it

One extra pass ONLY where quality matters: client-facing drafts, sales copy, proposals, code review verdicts, council verdict reports. Never on trivial replies, short internal notes, or quota-tight moments. Each pass costs one more model call; on Gemini free tier that means self-refine is off by default and on only for the named cases.

## Rules

- The critique must name weaknesses, not vague "could be better".
- The rewrite keeps what scored well; fix the listed weaknesses only.
- The final output is still labelled UNVERIFIED model output when it is.
