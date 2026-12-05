# Deployment (free tier only, Rs 0)

Method per owner briefs: Dec 1 Render migration mission + Dec 5 cloud brief.
Order: GitHub first, then hosting, then DB, then automation, then AI APIs.

1. GitHub (code + backup + auto-deploy source)
   - Repo: spx-agency-os (private). Push via PAT (vault).
2. Hosting
   - Cloudflare Pages: static web/ dashboard at a fixed free https URL.
   - Render free web service (render.yaml): Python backend (worker, phone
     server, Telegram bot). Free instances sleep when idle and have monthly
     hour limits - documented, not hidden. Alternative: Railway (API token in
     vault) or Fly.io (token in vault) if Render free is unsuitable.
   - The owner already has a Render account with "My project / Needs
     attention" - inspect that before creating anything new.
3. Database - Supabase free Postgres (2 projects, 500MB each). Migrates
   tasks/leads/review queue off JSON files. Pause-after-idle on free tier;
   a daily ping prevents it.
4. Automation - Activepieces free (cloud free tier, or self-hosted later).
   Optional: existing worker+supervisor already cover core loops.
5. AI APIs (free tiers, verify limits at signup):
   - Google AI Studio (Gemini), Groq, OpenRouter free models.
   - Keys come from the owner's own accounts, stored in vault, never in repo.
   - Local model (smollm2-360m) stays as offline fallback.
6. Telegram dashboard - existing tg_center.py bot; owner-only (chat id
   whitelist). No posting anywhere without the owner's go.

## Security rules (standing)
- No secrets in the repo, logs, screenshots or pages.
- No paid service, card, or free-tier bypass.
- Outbound messages are drafts until the owner approves.
