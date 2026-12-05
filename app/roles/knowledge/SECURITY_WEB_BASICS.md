# Web and app security basics (every client site and the gym app)
1. Limit login attempts (lock after 5 tries, slow down).
2. Hash passwords with a slow hash (argon2 or bcrypt). Never store or log them.
3. Validate every input on the server, not only in the browser.
4. No secrets in client code. Keys live in env or the vault.
5. Escape all output; no inline user text in HTML.
6. Every owner action needs the owner session; writes need a header check.
