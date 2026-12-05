# kb-agent-infra-patterns
Use when: reference for agent infra patterns (copied from our own verified knowledge note roles/knowledge/agent-infra-patterns.md; where it says SKIP, REAL-but-paid or needs keys, that tool is NOT installed and only the idea applies).

# Agent infra patterns (context and tool management) - from TrueFoundry AI Gateway reel

Source: owner's reel @visuals.uday, 2026-12-02. Product identified ON SCREEN: TrueFoundry AI Gateway (chat UI, toggles: Deferred tools / Compaction / Code Mode / Result offload, per-action approval cards, any-provider config).

VERDICT: REAL product, commercial SaaS, NOT open source. Pricing verified on truefoundry.com/pricing (2026-12-02): Developer tier $0 "free forever" - up to 3 users, 10K requests & tool calls/user/month, 5 model accounts, 1 virtual model group. Pro $25/user/month. Self-host (VPC/on-prem) is Enterprise-only (paid). We do NOT adopt the product (our own router + providers.json already does any-provider routing free); we mine the patterns.

## The four toggles vs what we already have

1. DEFERRED TOOLS: do not load every tool/skill definition into context up front; load the one the task needs. WE ALREADY DO THIS: worker's pick_skills injects only the matched SKILL.md; self-study loads the named skill only. Same idea, ours is coarser.
2. COMPACTION: when the conversation grows, summarize old turns instead of dropping them. OURS: providers.py head+tail compression at 12k chars (free, lossy in the middle). Their summarize-first approach is better for long client threads but costs an extra call. Rule for us: summarizing compaction only on COUNCIL/long-document routes where the middle content matters; head+tail stays for routine tasks.
3. CODE MODE: let the model write and run code instead of many small tool calls. Ours: the worker already asks for complete deliverables (html blocks) rather than tool-chatter.
4. RESULT OFFLOAD: large tool results go to FILES, context keeps a reference. WE ALREADY DO THIS: outputs/task-N.md + learning-log notes capped at 380-500 chars.

## The one pattern worth adding when cheap

Per-action APPROVAL CARDS inside agent flows (their refund example: action + parameters + Approve/Deny before execution). We have approval cards for OUTBOUND messages; extend the same card shape to any MONEY or EXTERNAL action inside a task (e.g. a proposed purchase, a deploy). Status: concept noted; wire when a task needs it.
