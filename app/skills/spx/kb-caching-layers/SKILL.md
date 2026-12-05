# kb-caching-layers
Use when: reference for caching layers (copied from our own verified knowledge note roles/knowledge/caching-layers.md; where it says SKIP, REAL-but-paid or needs keys, that tool is NOT installed and only the idea applies).

# Caching layers: client, CDN, gateway, Redis, database (education note, 2026-12-02)
Source reel: owner-forwarded "Decode with Kiran" system-design explainer. Concept only, paraphrased; cross-checked against https://redis.io/blog/cache-layer-architecture-guide/ and https://zeroexp.dev/library/caching-layers-overview
Order a request passes, each layer answers some requests so the next sees fewer:
1. Client cache: browser HTTP cache or app store. Private to one user. Controlled by Cache-Control, ETag, Last-Modified. You cannot clear it from the server; you wait for expiry or change the file name (versioned URLs).
2. Edge CDN: shared copies near users. Best for static files and public pages. Purge on deploy.
3. API gateway cache: short-lived copies of public API responses at the front door. Never cache per-user data without a user key.
4. Distributed in-memory cache (Redis): holds sessions, hot query results, counters, between app servers and the database. Needs an expiry (TTL) and a plan for invalidation.
5. Database (its own buffer/page cache): the source of truth.
Rules of thumb: cache the cheapest-to-be-stale data closest to the user; the hard part is invalidation, not storage; always say how long stale data is acceptable.
For us (gym software, small apps): layers 1 and 2 (static hosting with versioned file names) cover almost everything at Rs 0. Redis is not needed until real traffic exists.
