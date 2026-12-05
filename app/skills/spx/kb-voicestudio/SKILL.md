# kb-voicestudio
Use when: reference for voicestudio (copied from our own verified knowledge note roles/knowledge/voicestudio.md; where it says SKIP, REAL-but-paid or needs keys, that tool is NOT installed and only the idea applies).

# VoiceStudio - local AI voice studio (verified 2026-12-02)

Reel: @mohitaipulse. Reel's link had a typo (dedeprash). Real repo:

- **Repo**: https://github.com/debpalash/VoiceStudio - 114,426 stars, 12.7k forks (GitHub API, 2026-12-02)
- **License**: AGPL-3.0 - free INCLUDING commercial use under AGPL terms (their site says so plainly). Optional paid "Pro" = commercial license + multi-device, aimed at teams. A one-person agency producing client audio with the free app is inside the license.
- **What it really does** (matches reel): voice clone from ~3s clean reference, voice design from text description, video dubbing (keeps speakers + timing), dictation/transcription, PDF/EPUB to audiobook. 646 languages. Local REST API + MCP at localhost:3900. No account needed for the free app.
- **Engines**: default k2-fsa/OmniVoice; model manager with dozens of engines. **Model weights have their OWN licenses** - check each model's license in the Model Manager before paid client output (same rule as LTX/FLUX).

## Honest catch vs the reel
- "FREE ElevenLabs alternative vs $330/mo": $330/mo is ElevenLabs' top Scale plan; cheaper tiers exist. The free/local claim itself is TRUE.
- "No signup" true for the desktop app. "Runs offline" true after models are downloaded.

## The wall for us: RAM
- Their FAQ: **~8 GB RAM to start**, ~10 GB disk. Our sandbox has 2 GB - it CANNOT run here (Chatterbox/VoiceBox already OOM-proved the ceiling). No point attempting it in this sandbox.
- Real route: Owner's own laptop IF it has 8+ GB RAM (check first). Colab is not a target - it is an Electron desktop app, not a notebook workload.

## Setup + test render plan (when on an 8GB+ machine)
1. Install: `curl -fsSL https://voicestudio.sh/install | sh` (Linux x64 desktop needed; headless server won't show the app).
2. Open Voice cloning, record 10-20s clean reference of HIS OWN voice (only clone voices with owner permission - their rule and ours).
3. Generate a 30s Hindi agency intro: who we are, what we deliver. Check the model's license tag first.
4. Deliverable test: dub a 30s English clip to Hindi; verify speaker timing holds.
5. If quality passes, this becomes the agency's voiceover/dubbing service: Hindi + regional language client videos at zero marginal cost.

## Use cases for the agency
- Hindi/regional voiceovers for client reels and ads (big local market, zero per-character cost)
- Dubbing client videos English<->Hindi
- PDF/brochure to audio for local businesses

Source: repo + docs fetched 2026-12-02. Reel oversold the comparison but the core tool is real.

## UPDATE 2026-12-02 (late): no PC available - verdict on Colab
Owner has NO laptop/PC (Android phone only). Checked the Colab route:
- VoiceStudio's only headless route is the official Docker image (ghcr.io/debpalash/voicestudio, bundles backend + web UI over HTTP). Colab free tier HAS enough RAM (~12GB vs the 8GB need) and a T4 GPU, BUT Colab runtimes cannot run a Docker daemon, so the supported image cannot run there.
- A from-source backend on Colab (`bun run setup:api`) is theoretically possible but unverified, fragile, and every Colab session re-downloads 5-10GB of models. Not worth it as a service path.
- **VERDICT: PARKED until he has a PC (8+ GB RAM) or access to a real Docker host.** When he gets one, the plan above (install -> clone own voice with permission -> 30s Hindi test) is ready. Voice work stays on the todo list as a future service; nothing about it blocks the current client pipeline.
