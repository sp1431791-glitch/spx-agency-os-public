# AI video route: plan here, render on Colab T4 (runbook)

Approved by the owner 2026-12-02 00:06 IST - voice note on his verified WhatsApp: 'मेरा तरफ से सब हां है' (yes to everything from my side), covering this route as offered; confirmed in the observation record.

## The path
1. PLAN HERE (free, this sandbox): shot list per the ai-video.md patterns (3-view character refs, timestamped shots, focal length + lighting per shot, negative constraints). Output: a manifest.
2. PACKAGE: the open-higgsfield kit's google-colab-runner turns the manifest into a self-contained Colab notebook (ComfyUI + pinned nodes + model downloads).
3. RENDER ON COLAB FREE T4: he opens the notebook in HIS Google Colab, presses Run. Models download with HIS Hugging Face token (from Colab secret HF_TOKEN), shots render, outputs collect to his Drive/zip.
4. QC BACK HERE: still-qa / shot-qc on the outputs; honest limits in the client quote.

## What the HF token is for (and only for)
Downloading GATED open-weights models from Hugging Face inside Colab. Nothing else. The token is his own; it is never stored in the kit, never in chat, vault only.

## Gated models that need the token (from the kit's models.json, 2026-12-02)
- Lightricks LTX-2.5 family (video): ltx-2.5-22b-distilled-transformer, video/audio VAEs, spatial upscaler, gemma4-12b text encoder, LTX-2.3 IC-LoRA. License: Lightricks LTX-2 Community License - NOT OSI-approved, HAS USE RESTRICTIONS. He must open each repo page once and click "accept" for the token to work.
- Black Forest Labs FLUX-3-Klein family (images): flux3-image-klein base + int8, qwen prompt upsamplers. License: "other" - confirm before commercial use.

## LICENSE CAUTION for client (commercial) work
LTX-2 Community License and FLUX "other" licenses are NOT plain open-source. Before any PAID client video, read the current license on the model card and confirm commercial use is allowed at our scale. Personal/test renders are fine. This check is a required step in the worker flow, not optional.

## Hard rules
- No Colab job starts before the HF token is saved in the vault.
- Free Colab = T4, limited daily compute units: expect low-res clips, minutes per clip, daily caps. Paid Colab would be a client-quoted cost, never assumed.
- One render at a time; nothing auto-runs.
