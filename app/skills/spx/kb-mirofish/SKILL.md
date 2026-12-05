# kb-mirofish
Use when: reference for mirofish (copied from our own verified knowledge note roles/knowledge/mirofish.md; where it says SKIP, REAL-but-paid or needs keys, that tool is NOT installed and only the idea applies).

# MiroFish (swarm-intelligence prediction engine) - verification note, 2026-12-01

Source: owner's reel @phanik.ig ("Predict Anything"). The reel says "MiraFish"; the real project is MiroFish.

VERDICT: REAL and open source. github.com/666ghj/MiroFish (AGPL-3.0, ~87k stars, incubated by Shanda Group, engine = OASIS from CAMEL-AI). Site mirofish.ai.

What it is: you upload seed material (news, policy draft, report, story) + a prediction question. It builds a knowledge graph (Zep Cloud), generates persona agents, lets them post/react on two simulated social platforms for N rounds, then a report agent writes a prediction report. Directional scenario rehearsal, not a real forecast.

Why we are NOT installing it (free-constraint check, 2026-12-01):
1. HARD external dependency on Zep Cloud (graph memory). Independent test (WPP Research, May 2026): Zep free tier died after 3 runs and killed the simulation mid-run. New external account would also need the owner's yes.
2. High LLM consumption by design (thousands of agent calls per run; README itself warns to stay under 40 rounds). Our shared free Gemini quota would not survive routine use.
3. Heavy stack for our 2 GB RAM sandbox: Node 18+ frontend + Python 3.11/3.12 backend + graph memory.
4. Independent evaluation found the swarm added NO signal over a single plain LLM call on the same seed (same direction call, both wrong; swarm picked mega-caps by size). Setup is fragile (stale Docker image, hardcoded max-tokens bug with non-Qwen models).
5. No live data: agents reason only from the seed + model training. "Prediction" is only as current as what you paste in.
6. AGPL-3.0: if we ever modified it and offered it to clients over a network, we would have to offer our modified source to users.

The reel's "costs about a dollar" claim: one tester did spend ~$1 on gemini-2.5-flash-lite for a small experiment, but only after days of debugging, and Zep quota, not LLM cost, is the real wall.

What we keep instead: the CONCEPT already exists here in cheaper form - council arena mode (arena-mode.md: rival answers + attack + judge) covers the many-personas-disagree pattern without a new stack. If the owner ever wants true crowd-simulation for a client, revisit with a paid LLM budget and a Zep plan, quoted as a client cost first.
