# kb-kokoro-tts
Use when: reference for kokoro tts (copied from our own verified knowledge note roles/knowledge/kokoro-tts.md; where it says SKIP, REAL-but-paid or needs keys, that tool is NOT installed and only the idea applies).

# Kokoro TTS - the voice route that FITS our sandbox (verified + tested 2026-12-02)

Reel: @MadeToScale top-5 open AI list (#5).

## Verified facts
- Model: https://huggingface.co/hexgrad/kokoro-82M - 82M params, Apache-2.0 weights, commercial use allowed (model card says deployed in commercial APIs).
- v1.0: 8 languages, 54 voices. **Hindi is supported: 4 voices (hf_alpha, hf_beta female; hm_omega, hm_psi male)**. Honest grade: each is "C" overall, ~minutes of training data, so Hindi is usable but not premium. Source: VOICES.md in the HF repo.
- Scam warning on the model card: any site with "kokoro" in its domain (kokorottsai, kokorotts.net) is NOT affiliated. Use only HF/GitHub.

## Tested HERE (2GB / 1 CPU sandbox) via kokoro-onnx 0.6.1 + int8 model (88MB)
- Peak RAM 358 MB. No OOM. Load 0.6s.
- Hindi 6.5s clip generated in 10.7s (RTF ~1.6), English 4.4s in 7.6s. Slower than real time on 1 CPU but fine for batch voiceovers.
- Hindi intelligibility check: transcribed the generated audio back, the text matched my input exactly. Samples: /samples/kokoro_hi.wav and kokoro_en.wav on the hub. A human ear must judge the naturalness; I cannot.
- Install: venv in ~/kokoro_test (pip kokoro-onnx soundfile; models from github.com/thewh1teagle/kokoro-onnx release model-files-v1.0: kokoro-v1.0.int8.onnx + voices-v1.0.bin). Use lang="hi" with hf_alpha; "en-us" with af_heart.

## Limits (be honest with clients)
- NO voice cloning (fixed voices only). VoiceStudio stays parked for cloning.
- Hindi quality C-grade: fine for explainers/reels/ads voiceover, tell client it is AI voice. Short lines (<10-20 tokens) sound weak: bundle sentences.
- Do not claim a human voice. Label AI narration.

## Agency use
Hindi + English voiceovers for client reels and ads at zero cost; pairs with the Colab video route and Remotion for finished clips.
