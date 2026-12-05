# kb-dashboard-design-patterns
Use when: reference for dashboard design patterns (copied from our own verified knowledge note roles/knowledge/dashboard-design-patterns.md; where it says SKIP, REAL-but-paid or needs keys, that tool is NOT installed and only the idea applies).

# Dashboard design patterns (from a live trading-dashboard reel)

Source: owner's reel @equitylensindia (VERQUO AI dashboard), 2026-12-01. Design patterns only - no trading features. For designer role and hub pages.

1. RANKED LEADER TABLES: strongest/weakest lists, each row with a numeric score, color-coded (green = up/strong, red = down/weak, grey = neutral). Sort order carries the story; the score color is read before the number.
2. SMALL-MULTIPLES GRID: many small charts in a grid (a "radar") instead of one big chart - each cell one entity, same axes, so the eye compares shapes, not scales. Fit for us: per-role activity or per-task status sparklines.
3. LIVE-REFRESH STYLING: a small timestamp + pulsing dot ("updated 23:45, refreshes every 5s") near the header, never a spinner over the data. New data swaps in place; the page never blanks. (agents.html already follows this.)
4. SUMMARY STRIP ON TOP: one horizontal strip of headline counts (their ADV 238 / DEC 247 / FLAT 17 + a green-to-red bias bar) above the detail panels. Numbers first, panels second.
5. FLOW VISUAL: a radial/arc flow (bullish green arcs one side, bearish red the other, thickness = magnitude) for many-to-one relationships. Beautiful but expensive to build; only for a hero panel, never for routine data.
6. DARK TERMINAL DONE PROFESSIONALLY: near-black background, thin hairline borders, small uppercase micro-labels, monospace for numbers only, one hue family per meaning (green up, red down, amber warn). No purple/blue AI glow, no gradients on panels, no emoji icons.
