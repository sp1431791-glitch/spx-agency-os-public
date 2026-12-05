# kb-soup-finetune-cli
Use when: reference for soup finetune cli (copied from our own verified knowledge note roles/knowledge/soup-finetune-cli.md; where it says SKIP, REAL-but-paid or needs keys, that tool is NOT installed and only the idea applies).

# Soup: one-YAML LLM fine-tuning CLI (verified real, 2026-12-02)
Source reel: owner-forwarded Spanish reel (@andrea.eskailet). Claims checked on the web; paraphrased.
- Real. Repo https://github.com/MakazhanAlpamys/Soup (GitHub page lists Apache-2.0, created 2026-02-20, about 10.7k stars at read time). Site https://trysoup.dev/ . PyPI https://pypi.org/project/soup-cli/ . Python 3.11-3.13 per the site.
- What it does: describe a run in `soup.yaml`, run `soup train`, get a LoRA adapter. Install `pip install "soup-cli[train]"`. Docs: https://trysoup.dev/docs/getting-started
- 4 GB claim: "layer streaming" keeps the frozen base in host RAM and feeds one decoder layer at a time to the GPU. Independent write-up (https://www.rupayanism.com/soup, 7 Sep 2026): Llama 3.1 8B, RTX 3050 4 GB, 3.32 GB peak, 119.6 tok/s. Caveats from that same write-up: measured on v0.72.2 and not re-run on a 4 GB card since; embeddings + LM head stay resident (2.10 GB of the 3.32 GB), so it is not "any model on any GPU"; streaming is opt in and marked BETA (`stream_layers: true`).
- Fits us: it is a TEXT LLM tool (chat tone, answers, tool-calling). Our agents run on free hosted LLMs, so a custom small model on our own tone is possible later, but it needs a GPU (Colab T4 free tier, his own action) and consented/own data only.
- Voice: the README lists audio/TTS training support, with native Sesame CSM audio training documented separately. Not verified by me and not a fit for Hindi/Hinglish today: see the voice feasibility notes before assuming it.
- Not installed, not run. Licence for the tool is Apache-2.0; the licence of the BASE model (e.g. Llama) still applies to the output.
