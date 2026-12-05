# SPX design rules: DESIGN is the first priority for every page and app (owner order 2026-12-02)
Goal: attractive, familiar, professional. It must not look AI-made.
## Owner's hard rules (never break)
1. True black background (#000), neutral greys, ONE accent at most (warm white). No purple, no blue AI look, no neon gradients, no glass blur, no glow.
2. No emoji as icons. Use simple line icons (inline SVG), one stroke width.
3. No fake data: no invented numbers, clients, reviews, scarcity. Empty states say so plainly. Demo content is labelled "sample".
4. 390 px phone width first; verify by screenshot before reporting; no clipped text, no sideways scroll.
## Familiar-pattern rules (reel @sohail_systems: only the rules shown in the reel; the other 10 are in a caption we do not have and are NOT invented)
- Copy layouts people already know: Instagram / ChatGPT / YouTube patterns (feed, chat bubbles, bottom tab bar).
- Rule 3: bottom navigation puts Home on the LEFT and Profile on the RIGHT.
- Rule 4: use familiar icons (house = home, magnifier = search, bell = alerts, person = profile, plus = create). Do not invent new icon meanings.
## Craft checklist (ideas from impeccable and Astryx, our own wording)
- One type scale (e.g. 12/14/16/20/28), one spacing scale (4/8/12/16/24), 2 radii at most (8 and 12).
- Text contrast >= 4.5:1; tap targets >= 44 px; 16 px minimum input text (no iOS zoom).
- Every list/screen has loading (skeleton), empty and error states.
- Consistent components: one button style, one card style, one chip style. Status = small outlined tag, not coloured blocks.
- Avoid AI tells: identical 3-card grids, gradient hero text, generic stock hero copy, emoji bullets.
## How to apply
Shared skin: web/black.css (link it last). New pages start from web/connect.html as the reference look. Roles designer, web-coder, app-coder, site-builder, qa-lead must read this file before building or reviewing UI.

## Backgrounds (optional depth, reel @bendoescareer "15 backgrounds to make designs less flat", 2026-12-02)
The reel lists: thermal gradients, 3D particles, fluted glass, Persian rugs, ASCII and pixels, marbled paper, CRT scanlines, crushed velvet, pressed flowers, damaged film, water ripples, wasp nest, iridescent shapes, foggy windows, liquid metal.
For our true-black + silver style only these fit. All are CSS-only or one small inline SVG, free, no library, no network call:
- Film grain (damaged film, subtle): `body.grain::after{content:"";position:fixed;inset:0;pointer-events:none;opacity:.07;background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/><feColorMatrix values='0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 .9 0'/></filter><rect width='160' height='160' filter='url(%23n)'/></svg>")}` (in black.css as class `grain`; applied on office.html as the trial).
- Fluted glass: vertical stripes `repeating-linear-gradient(90deg,#ffffff0d 0 2px,#00000000 2px 14px)` behind a card header, plus 1px grey edge. Use on hero strips only.
- CRT scanlines: `repeating-linear-gradient(0deg,#ffffff08 0 1px,#0000 1px 3px)` on terminal/log panels only.
- Foggy glass: card with `background:#ffffff08;backdrop-filter:blur(8px)` ONLY over a real image; our rule of no glass blur on plain black stays.
- Liquid metal / chrome: `linear-gradient(135deg,#2a2c30,#d8d4c8 45%,#2a2c30 60%,#8b9097)` as a thin border or a 2 px divider, never a big fill.
- 3D particles (subtle): a handful of 1-2 px white dots at 10-20% opacity, static or very slow; skip on low-end phones.
Rules: opacity <= 8% for texture; never behind body text without checking 4.5:1 contrast; respect `prefers-reduced-motion` (no animation); no purple/blue tints; no emoji; backgrounds carry no data, so nothing fake.

## Design tool reel (@madetoscale2026), verified 2 Dec 2026
- ui-ux-pro-max-skill (github.com/nextlevelbuilder/ui-ux-pro-max-skill): MIT, ~157K stars. Design-system generator skill (styles, palettes, fonts). Use as idea source only; override palette to black+silver.
- transitions.dev (github.com/jakubantalik/transitions.dev): ~6.6K stars, custom licence: free personal and commercial use, no resale as a competing library. 43+ motion patterns. OK for plain CSS motion ideas; respect reduced-motion.
- React Bits (github.com/DavidHDev/react-bits): ~53K stars, licence is MIT + Commons Clause (free inside our own apps and client sites, no reselling the components themselves). React-based and demos lean purple. Use only with black+silver tokens, backgrounds only if subtle.

## Production readiness (every app and page, measured on this sandbox 2 Dec 2026)
Lovable-style failures this prevents: (1) a crash like "cannot read properties of undefined (reading map)", (2) a full table scan under load.
1. Never call .map/.forEach/.filter on fetched data directly. Use `(d.items||[]).map(...)`, check `r.ok`, and show a "could not load" state. In Python use `.get(key, [])`.
2. A flat JSON file rewritten whole does not scale. Measured: 100,000 task rows = 76 MB, 0.56 s to load, about 1 s to add one row, about 460 MB RAM per process that loads it. Any list that can grow past a few thousand rows goes in SQLite (WAL mode) with an index on every column you filter or sort by (status, role, id). Measured on 100k rows: filtered query 0.0001 s indexed, add one row 0.0002 s.
3. Keep a small hot set in the file and archive the rest to the database (bridge/taskdb.py does this for tasks: 75.8 MB became 2.3 MB, add one row 0.024 s).
4. Before shipping a query, run EXPLAIN QUERY PLAN (SQLite) or EXPLAIN ANALYZE (Postgres). "SCAN" or "Seq Scan" on a big table with no index is a bug; add the index. A vague "make the DB fast" prompt is not a fix; name the table, the query and the plan.
5. Every list endpoint has a limit and a page cursor (default 50, max 500). No unbounded lists, no polling faster than 15 s, no more than one poll per open page.
6. Every outside call has a timeout, a capped retry with exponential backoff plus jitter, and one shared cool-down so parallel workers do not all hit a rate-limited free provider (worker.py chat_retry).
7. Limit input size on every endpoint (we cap request bodies at 4,000 bytes and titles at 300 characters) and rate-limit task creation.
8. Writes are atomic: write a temp file, fsync, rename. Under the same lock as every other writer. A sandbox kill mid-write truncated tasks.json twice before this rule.
9. Bounded concurrency: a fixed worker pool (3 here), never one thread per job. Memory: do not load a whole large file in every process.
10. Single points of failure: one machine, one tunnel, one free LLM provider. State them in the report; do not claim high availability.
Honest ceiling on this free sandbox (1 CPU, 2 GB RAM, restarts about every 5-10 min, free LLM rate limits): the STORE now holds 100k+ tasks fast, but the agents themselves finish only a few tasks per minute. 1 lakh jobs arriving together would queue, not finish, and the sandbox restarts would interrupt them. Real throughput needs paid hosting and paid model capacity.
