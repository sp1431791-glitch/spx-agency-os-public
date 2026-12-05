# kb-vuln-harness
Use when: reference for vuln harness (copied from our own verified knowledge note roles/knowledge/vuln-harness.md; where it says SKIP, REAL-but-paid or needs keys, that tool is NOT installed and only the idea applies).

# Defensive code-review harness (find, disprove, report)

Pattern from the owner's reel @SCALEBYSARTHAK, descending from Cloudflare's public writeup "Build your own vulnerability harness" (blog.cloudflare.com/build-your-own-vulnerability-harness/), verified 2026-12-01. For the bug-hunter role and qa-lead.

## Scope, hard limit

OUR OWN code only: the agency codebase and the owner's client builds. Never external systems, never third-party sites, no offensive capability, no pentest frameworks.

## The pass

1. FIND: review the diff or file for the classic bug classes: secrets in code, SQL injection, path traversal, XSS, unvalidated input, prompt-injection paths in anything that reads external content, auth checks skipped, unsafe file handling.
   Three explicit money-losing checks (source: owner's reel @computer_hub, Hindi, 2026-12-01 - the reel advertises a paid product; the checks themselves are standard and free):
   a. API key or secret hardcoded in CLIENT-SIDE code (anything shipped to a browser or app: js, html, android). Keys must be referenced via env/server only, never a literal.
   b. Database tables without row-level security rules (RLS on EVERY table, no table readable/writable by default).
   c. Any key or secret about to be committed or pushed to git. If a key was ever pushed, it is compromised: revoke and rotate, do not just delete the commit.
2. DISPROVE: before reporting, a second pass tries to DISPROVE each finding: is the input actually reachable, is the secret a placeholder, is there a guard elsewhere? A finding that survives attempted disproof is real enough to report. This is the step that kills false positives (Cloudflare's verifier stage).
3. REPORT: each finding gets severity, file and line, why it survives disproof, and the smallest fix. No finding without the disproof note.

## Rules

- One harness pass on every client-facing build and on agency code changes that touch auth, files, network, or secrets handling.
- Findings go into the normal learning log as lessons so the same bug class dies once.

## Pre-deploy audit (added 2026-12-01, @computer_hub reel)

Before any client delivery or deploy, run one extra pass limited to: (a) grep the deliverable for key/secret patterns (api_key, sk-, AIza, Bearer, password =), every hit must resolve to an env var or server-side reference; (b) confirm every database table has an RLS rule; (c) confirm nothing secret is staged for git. The audit result (CLEAN or findings) goes on the task output. The worker hook already fires this harness on every web-coder/app-coder code write; the pre-deploy pass is the same checks run once more at delivery time.
