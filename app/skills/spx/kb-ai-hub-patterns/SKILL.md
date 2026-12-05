# kb-ai-hub-patterns
Use when: reference for ai hub patterns (copied from our own verified knowledge note roles/knowledge/ai-hub-patterns.md; where it says SKIP, REAL-but-paid or needs keys, that tool is NOT installed and only the idea applies).

# Patterns mined from patchy631/ai-engineering-hub (verified real: MIT license, ~42k stars, active)

Source: owner's reel @AI.HARSSH + repo read 2026-12-01. Concepts paraphrased, no code copied. Repo is a folder collection of tutorials; most need paid APIs or heavy stacks, so we mined patterns only.

## 1. Corrective RAG (from corrective-rag/workflow.py) - USABLE FREE

Loop: retrieve from local sources -> GRADE each retrieved chunk for relevance with a cheap model call -> if any chunk fails, REWRITE the query (a dedicated transform prompt) and search again -> answer only from chunks that passed.
Fit for us: our learner and research roles already fetch sources. The missing step is the grader: before a source feeds a lesson or a client answer, one short call asks "is this chunk relevant to the question, yes/no and why". Failed chunks trigger a rewritten query, not a shrug. Cost: 1-2 extra calls per research task; worth it on client-facing research only.
Their web fallback uses Linkup (paid); ours is the free search we already have.

## 2. Layered context assembly with a source hierarchy (from context-engineering-pipeline) - USABLE FREE

Their pipeline combines tool outputs, chat history and long-term memory under a token budget with an explicit HIERARCHY of which source wins. We already do pieces (council brain retrieval, router head+tail compression). The upgrade: order context by authority - role rules > verified facts > retrieved knowledge > model prior - and when the budget forces a cut, cut from the bottom of the hierarchy, never the top. Applies to council seat prompts and worker task prompts.

## 3. Confidence-scored answers (from trustworthy-rag) - ALREADY COVERED, free version exists

Their version needs Cleanlab TLM (paid API) + LlamaParse (freemium): a trust score with reasoning on every generated answer. We already have the free equivalent: self-refine (rate /10, 3 weaknesses, rewrite) wired on client-facing roles, and the vuln-harness disprove step. Skipped.

## Skipped and why

- All RAG-variant folders (colbert, modernbert, multimodal, graphiti, groundX, eyelevel...): need vector DBs, embedding services or paid APIs.
- MCP servers, flight/hotel booking crews, podcast generation, fine-tuning (GRPO/DeepSeek), voice agents: paid APIs, GPU, or Docker heavies. Fine-tuning is pointless under free constraints.
- multi-agent deep researcher / omnigraph: our council + arena already cover multi-agent reasoning cheaper.
- zep-* folders: Zep is the quota wall we documented in mirofish.md.
