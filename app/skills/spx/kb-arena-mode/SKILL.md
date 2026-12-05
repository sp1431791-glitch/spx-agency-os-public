# kb-arena-mode
Use when: reference for arena mode (copied from our own verified knowledge note roles/knowledge/arena-mode.md; where it says SKIP, REAL-but-paid or needs keys, that tool is NOT installed and only the idea applies).

# Arena mode (many rival answers, attack, one survives)

Source: owner's reel @CASTT.AI (Spanish), 2026-12-01. Paraphrased.

Idea: do not ask one model for 100 variants. Send the task to many agents that each take a DIFFERENT approach, then have them attack each other's answers until one survives.

How we map it to the council (engine.arena, council_server /council/arena):
1. N rivals (3 to 5), each forced into a different approach: conservative, aggressive, contrarian, customer-first, numbers-first.
2. Each rival attacks the next rival's answer (3 weak points, SURVIVES or FALLS).
3. A judge picks the survivor (or which parts to combine), with the strongest surviving objection and the cheapest test.

Use for: big strategy calls, client proposals. Not for routine tasks.
Cost: 2N+1 provider calls (N=4 is 9 calls) on the council route, which uses the shared Gemini free quota. So it is MANUAL: the API refuses unless the request carries arena:true. Never a default, never scheduled. Output is UNVERIFIED model advice.
Related: self-refine.md (single-model rewrite loop, cheaper), vuln-harness.md (same find-then-disprove idea).
