# SPX Technologies - AI Agency OS

Autonomous AI agency operating system: 37 specialist agents in 9 departments,
a Master Brain (worker + council) that distributes tasks, a self-healing
supervisor, a phone/PWA dashboard, a 3D agency HQ, and a Telegram control bot.

Built to run at Rs 0: free hosting, free database, free AI APIs, open-source
automation. No paid services, no card required.

## Components
- `app/bridge/` - core: worker.py (Master Brain executor), supervisor.py
  (auto-heal: restarts crashed services, heals tunnel, selftest snapshot/restore,
  safe retry), tg_center.py (Telegram control bot), phone_server.py (PWA),
  stream_server.py, dashdata.py, council_server.py, taskguard.py, ctl_server.py,
  upgrader.py, upgrader2.py (self-improvement loops).
- `app/roles/` - agent role definitions + knowledge library.
- `app/council/` - advisory council agents.
- `app/skills/` - skill library (third-party skills fetched by `skills/_gen.py`,
  see `skills/THIRD_PARTY.md`).
- `web/` - static dashboard pages (served by phone_server / any static host).
- `tests/` - selftest suite run by the supervisor every 10 min.

## Run locally / sandbox
`./restart_all.sh` starts everything (web, phone server, stream, worker,
Telegram bot, supervisor). Set env first (see docs/OWNER_SETUP.md).

## Deploy (free tier)
See docs/DEPLOYMENT.md: GitHub -> Render or Cloudflare Pages (site), Supabase
(database), Activepieces (automation), free LLM APIs (Gemini/Groq/OpenRouter)
with the local model as offline fallback.

## Honest limits
- The free tunnel address rotates; the supervisor rewrites CURRENT_LINK.txt.
- Local fallback model (smollm2-360m) is small; quality comes from free API tiers.
- No feature is marked working unless tested. See docs/STATUS.md.
