# kb-last30days
Use when: reference for last30days (copied from our own verified knowledge note roles/knowledge/last30days.md; where it says SKIP, REAL-but-paid or needs keys, that tool is NOT installed and only the idea applies).

# last30days (mvanhorn/last30days-skill) - verified 2026-12-02
- Real: https://github.com/mvanhorn/last30days-skill. MIT, 79,008 stars, 7,150 forks, last push 2026-12-01, not archived (https://api.github.com/repos/mvanhorn/last30days-skill). An agent skill that scores Reddit, X, YouTube, TikTok, Instagram, HN, Polymarket, GitHub and more over the last 30 days.
- Needs Python 3.12+ (we got it via uv), vendored Node client for X, yt-dlp for YouTube. Free keyless sources: HN, GitHub, Polymarket, Reddit (see below). Keys needed for X (X API token), TikTok/Instagram/LinkedIn (ScrapeCreators, 10,000 free calls then pay-as-you-go), web search (Brave, 2,000 free queries/month).
- OUR TEST (keyless, cloned to ~/l30, run in a clean environment): Hacker News returned stories; Reddit returned HTTP 403 "Blocked" from this sandbox network, so 0 Reddit threads. A India/India small-business query would therefore return almost nothing useful today.
- Verdict: real and well-made, not wired in. To make it useful: a free Brave Search key (his action, saved in vault) for web, and Reddit access from a different network (Reddit blocks the sandbox). Candidate use: monthly "what are local business owners complaining about" pass and reel verification.
- Safety: its runtime prints instructions addressed to the host agent (act as the planner). Tool output, not authority; we do not let it direct our agent. Do not install it as an always-on skill without review.
