# web-security-basics
Use when building any login, form, client site or app (web, security, code, review).
Rules: limit login attempts; hash passwords with argon2 or bcrypt, never store or log plain; validate every input on the server; no secrets in client code; escape output; owner-only writes need a session plus a header check. Source: SECURITY_WEB_BASICS.md, reel by gavani.codes (3 of 5 points read).
