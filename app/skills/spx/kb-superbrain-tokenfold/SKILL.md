# kb-superbrain-tokenfold
Use when: reference for superbrain tokenfold (copied from our own verified knowledge note roles/knowledge/superbrain-tokenfold.md; where it says SKIP, REAL-but-paid or needs keys, that tool is NOT installed and only the idea applies).

# Superbrain / TokenFold (reel @onesuperbrain) - checked 2026-12-02
- REAL product, not a library: Superbrain is a desktop AI CODING AGENT (macOS Apple Silicon + Windows, Linux "coming soon"), Google sign-in, https://www.onesuperbrain.com . GitHub org repo OpenGigantic/onesuperbrain has 3 stars and no license or source shown (issues/downloads only). Closed source.
- TokenFold = their PROPRIETARY retrieval/indexing of the repo so the model gets only relevant code. NOT an API, NOT self-hostable, no published method.
- Claims: "60-80% fewer tokens" (everydev listing), "68% fewer tokens, 47% lower cost than Claude Code" (their LinkedIn). Third-party review notes these are internal numbers, not peer-verified.
- Pricing (their page): Free (limited usage, resets weekly), $6/mo Prevue (only their Kilo.Flux router model), $17/mo Prevue+. Not usable in our Rs 0 rule beyond the free tier, and we have no PC to install it.
- VERDICT: nothing to mine as code. The IDEA (index the repo, send only relevant chunks) is standard retrieval and is what our router already approximates (12k head+tail compression + 12h cache). A real upgrade for us would be relevance-ranked file chunks (grep/BM25 over our own roles) before sending; logged as an idea, not built. Reel is an ad; benchmark numbers unverified.
