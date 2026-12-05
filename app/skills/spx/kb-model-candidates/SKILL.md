# kb-model-candidates
Use when: reference for model candidates (copied from our own verified knowledge note roles/knowledge/model-candidates.md; where it says SKIP, REAL-but-paid or needs keys, that tool is NOT installed and only the idea applies).

# Model candidates (evaluated, not installed)

## HY-MT translation (Tencent) - evaluated 2026-12-01, from owner's reel @AIGURUJI97
- Real: huggingface.co/tencent/Hy-MT3-1.8B-GGUF (Apache-2.0) and Hy-MT2-1.8B-GGUF (Tencent HY Community License, check terms before commercial use). GitHub: Tencent-Hunyuan/HY-MT.
- GGUF for llama.cpp, 1.8B params, Q4 about 1-1.5 GB. 92+ languages incl. Hindi, keeps formatting, tone control, offline.
- Verdict: strong candidate for the agency Hindi-English translation layer. Prefer Hy-MT3 (Apache-2.0). Sandbox has 2 GB RAM, so a Q4 with a small context might run but tight. NOT wired into anything; test first.

## Ming-Image-0.2-Design (inclusionAI / Ant Group) - evaluated 2026-12-01, from owner's reel @AIGURUJI97
- Real: huggingface.co/inclusionAI/Ming-Image-0.2-Design, MIT license, about 6B params, repo 52.9 GB.
- Strengths: accurate text rendering, website/editorial/e-commerce design layouts; reported #1 open model on Artificial Analysis text-to-image at release.
- Verdict: candidate tool for the designer role's future image work. Far beyond this sandbox (needs a GPU box with 16+ GB VRAM). Not installed; reference only.
