# kb-open-ai-top5-reel
Use when: reference for open ai top5 reel (copied from our own verified knowledge note roles/knowledge/open-ai-top5-reel.md; where it says SKIP, REAL-but-paid or needs keys, that tool is NOT installed and only the idea applies).

# Reel @MadeToScale "5 AI" list - claim check (2026-12-02)
- #5 Kokoro: REAL, Apache-2.0, 82M; "runs on normal laptop" TRUE (we ran it in 358MB). See kokoro-tts.md.
- #3 Qwen 3.8: REAL. huggingface.co/Qwen/Qwen3.8-2.4T-A95B, 2.4T total / 95B ACTIVE (MoE). Card says "for the first time brings a Qwen-Max-class model to open release". Oversold part: "run on your own server" - 2.4T weights need a multi-GPU cluster; for us it is API-only. Weights license not confirmed from the fetched text (check before commercial self-hosting).
- #2 Kimi K3: REAL. huggingface.co/moonshotai/Kimi-K3, 2.8T total / 104B active, 1M context. License is the custom "Kimi K3 License" (not plain MIT/Apache; read before commercial use). The "#1 frontend coding leaderboard" claim is NOT verified by us (reel cites an Oct 2026 report). Same hardware wall.
- #1 hidden agent, "2,58,000 stars": almost certainly Hermes Agent by Nous Research (NOUS logo in final frame). Repo github.com/NousResearch/hermes-agent: 267,282 stars today, MIT. 258k was the count about 2026-10-30, so the reel number is a month stale, otherwise true. Strongly consistent with the reel, identification is our inference.
- The catch: "comment AI5" is engagement bait for a DM funnel. Ignore the mechanic; the facts above are public.
- Takeaway: big models are cloud-API only for us; only Kokoro and Hermes-style agents fit a free stack.
