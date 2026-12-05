# Design systems: Astryx (Meta) - verification + what to take

Source: owner's reel @nine.agents, 2026-12-02. VERIFIED REAL: github.com/meta/astryx, MIT license, ~34k stars, created Jan 2026, actively maintained (pushed today), latest release v0.7.17 (beta, matches the reel). Press coverage (InfoQ, MarkTechPost) confirms: Meta open-sourced its internal design system, agent-ready (CLI + MCP server, scaffold, templates, theme generation, machine-readable docs), React 19 + StyleX, 150+ accessible components, seven themes. The "92 vs shadcn/ui 96" score is the reel's claim from an unnamed report - unverified, treat as marketing.

## What to take for client sites (designer role, his bar: true black, professional, no AI-purple, no emoji icons)

1. THEME AS TOKENS, not ad-hoc CSS: one file of design tokens (colors, spacing scale, radius, type scale) that every component reads. His bar becomes tokens: bg true black (#000 or near), one accent hue per meaning, no purple/blue gradient pair, icons from a licensed icon set (SVG), never emoji.
2. ACCESSIBILITY AS DEFAULT: their components ship focus states, contrast, keyboard nav. Client sites get the same: visible focus ring, contrast-checked text on the true-black background (white on black passes easily; dimmed grey needs checking).
3. DENSITY + HIERARCHY over decoration: professional look comes from spacing scale and type hierarchy, not gradients/glows. (Matches dashboard-design-patterns.md.)

## Fit vs our free stack (honest)

- Astryx needs React 19 + a build step (npm, StyleX compile). Our standard client site is static HTML/CSS on Cloudflare Pages - a React build is heavier than most small clients need.
- USE IT when: the client project is app-like (dashboard, portal, multi-page product) and a build step is justified. Its agent-ready docs/templates speed up exactly our kind of build.
- SKIP IT when: a 5-page business site. There, apply the TOKEN structure manually in plain CSS (one :root block) - same discipline, no build step.
- Beta caution: v0.7 API can change; pin the exact version in any client project.

## Skeleton screens instead of spinners (source: owner's reel @yogesh_creatives, 2026-12-02; standard UX pattern, no vendor claim to verify)

- Rule: while data loads, draw grey placeholder blocks in the real content's shape (title bar, text lines, cards) instead of a bare spinner or the word "loading". The page structure appears at once, so it reads as faster and nothing jumps when data lands. A spinner says only "wait".
- Use it for: lists, card grids, dashboards, detail panels, route/result panels. Do NOT use it for very short waits (under about 300 ms) or for actions with no content shape (a submit button: use a disabled state and a short label).
- Build rules for our true-black bar: neutral grey blocks (#1a1d22), a faint white shimmer, no colour accent. Respect prefers-reduced-motion (no shimmer). Match the real layout (same card height and grid) so there is no layout shift. Replace the skeleton with real content in the same container (innerHTML swap).
- Applied in the agency app (shared file app/web/skeleton.css, classes .sk .l .t .b .card .skg .skrow): agents.html card grid, learn.html stats + list, index.html "who is doing what now", router.html table, map.html route panel. Tested on agents and learn at 390 px.
- Client sites: put the same ~12 lines of CSS in the one :root/stylesheet and server-render skeleton markup for any section that waits on an API.

## Logo test checklist (reel @gg.designhub "most logos fail test no. 03", 2026-12-02; paraphrased, concept only)
Run every logo or avatar through these before showing it to the owner:
1. New-customer test: would someone who has never heard of the brand remember it after one look?
2. Small test: still readable at app-icon size (about 48 px and 16 px favicon).
3. No-colour test: in pure black and white, does the shape alone still carry it?
4. No-name test: with the brand name hidden, is the mark itself recognisable?
5. (Fifth test was cut off in the reel frames; unverified.) Likely versatility: works on light, dark and busy backgrounds. We adopt it as our own check, not as a claim about the reel.
Verify by actually rendering the logo at those sizes and in greyscale (screenshot or ImageMagick) before reporting. Do not just describe it.

Owner's standing rules that apply on top (from earlier owner instructions relayed by main):
- No emoji icons.
- No purple/blue "AI look". The reel's example mark is purple; take the checklist, not the example.
- The logo must match inside and outside the app (same mark in icon, header, social avatar).
- Gym app: black and silver.
- True black base, professional, no fake imagery passed off as real.
