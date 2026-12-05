# kb-architecture-blueprints
Use when: reference for architecture blueprints (copied from our own verified knowledge note roles/knowledge/architecture-blueprints.md; where it says SKIP, REAL-but-paid or needs keys, that tool is NOT installed and only the idea applies).

# Visual architecture blueprints before building (client-approval step)

Source: owner's reel @WOKE_ENGINEER, 2026-12-01. The reel shows app architecture as connected node graphs (services/components as nodes, data flow as edges) plus a "Developer Flow" page.

TOOL IDENTIFICATION: UNVERIFIED. The reel shows no product name. Two different screens appear: a white canvas of code-file cards wired as a graph (this family: codebase-diagram tools such as gitdiagram/CodeSee/repowise) and a dark node editor with "Tool Router / Approval Gate" nodes (this family: agent-workflow editors such as LangFlow/Flowise). It is NOT confirmable as Firebase Studio or Gemini canvas from the frames, so no name is claimed here. The pattern below does not depend on the tool.

## The pattern (for architect / designer / build-lead)

Before building an app, produce a one-page VISUAL ARCHITECTURE BLUEPRINT and get the client (or the owner) to approve it before code:
- NODES = services and components (frontend, auth, database, AI calls, analytics, integrations), each one line: what it is and who owns it.
- EDGES = data flow, labelled with WHAT data moves (not just a line).
- Mark every EXTERNAL dependency and every place money or secrets move.
- The blueprint is the approval artifact: the client approves the picture, not a paragraph.

## Free implementation for us (no installs)

Mermaid (MIT). The architect role outputs a ```mermaid block (flowchart LR; nodes as services, labelled edges as data flow). Mermaid renders free in any browser via mermaid.js (MIT, vendored like three.js when a page needs it) or pasted into mermaid.live. One provider call produces the diagram text; no paid tool needed.
Prompt skeleton: "Produce a Mermaid flowchart of this app's architecture: nodes = services/components (one line each), edges = labelled data flow. Mark external dependencies with ((double circle)) and any node touching money or secrets with a thick border. Under 20 nodes."
