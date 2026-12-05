# kb-bbot-osint
Use when: reference for bbot osint (copied from our own verified knowledge note roles/knowledge/bbot-osint.md; where it says SKIP, REAL-but-paid or needs keys, that tool is NOT installed and only the idea applies).

# BBOT (OSINT / attack-surface scanner), known free tool
Verified 2026-12-02 via https://api.github.com/repos/blacklanternsecurity/bbot : licence AGPL-3.0, about 11.4k stars, last push 2026-12-02, not archived. Repo: https://github.com/blacklanternsecurity/bbot . Source: owner-forwarded feed recording. Not installed, not run.

## What it is
A recursive internet scanner (Black Lantern Security): subdomain enumeration, web spidering, email gathering, web scanning, modules chained automatically.

## Possible use for us
- Attack-surface check of the owner's OWN domains and apps.
- A security-audit offer for a client, ONLY with the client's written permission for their exact domains.

## Rules
- Defensive use only, on assets we own or have written permission to test. Scanning others' systems without permission can be illegal (India IT Act s.43/66) and gets IPs blocked.
- AGPL-3.0: running it for ourselves is fine. If we modify it and offer it as a network service to others, we must publish our changes. Use it as an unmodified tool, do not bundle it into a product.
- Heavy for the 2 GB sandbox; run small scopes or on a Colab/VM. Passive modules first.
- Some modules want free API keys; none needed to start.
