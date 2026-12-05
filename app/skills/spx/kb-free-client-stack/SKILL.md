# kb-free-client-stack
Use when: reference for free client stack (copied from our own verified knowledge note roles/knowledge/free-client-stack.md; where it says SKIP, REAL-but-paid or needs keys, that tool is NOT installed and only the idea applies).

# Standard FREE stack for small client projects ("₹0/month stack")

Source: owner's reel @SOHAIL_SYSTEMS, 2026-12-01; limits verified against Cloudflare's own pricing docs the same day. For deploy-helper and architect roles when quoting client hosting.

## The stack
GitHub (repo) -> Cloudflare Pages (static frontend) -> Workers (backend/API) -> D1 (SQLite database) -> R2 (file storage) -> Cloudflare DNS. AI calls via free tiers (Groq / Gemini / Cloudflare Workers AI).

## Real free limits (verified from developers.cloudflare.com, 2026-12-01; re-check before quoting a client)
- Workers: 100,000 requests/day, 10 ms CPU per invocation. Fine for a small business site API; a busy app or long-running job will hit the CPU cap first.
- Pages: static frontend, free (build minutes limited; static requests effectively unlimited for a small site).
- D1: 5 million rows read/day, 100 thousand rows written/day, storage in low GBs. Fine for leads, bookings, content; not for analytics-scale writes.
- R2: 10 GB-month storage, 1M Class A + 10M Class B operations/month, ZERO egress fees (this is the killer feature vs AWS).
- Workers AI: small daily free allocation of neurons; real AI features need a paid plan or an external free provider (our router pattern).

## When the client starts paying (the honest line)
- Workers Paid is $5/month when daily requests or CPU time outgrow free. That is the FIRST paid step, not before.
- Pay when: traffic is real (100k+ requests/day), heavy CPU (image/video work), D1 writes > 100k/day, R2 > 10GB.
- Always quote the client the free tier as the starting point and name the exact limit where money starts. Never promise "free forever".

## Notes
- One Cloudflare account can host many small client sites; keep each client in its own project for clean handover.
- Vendor-lock honesty: D1/R2 are Cloudflare-specific; for a client who may outgrow it, say so and document the exit path (data export, standard SQLite).
- This stack does NOT fit: heavy backends (long jobs, big RAM), real-time video, anything needing a persistent server process - those need a VPS and a paid quote.
