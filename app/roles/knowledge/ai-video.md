# AI video: consistent characters and cinematic look

Techniques extracted from the owner's shared reel @MYMINDBASE.AII (AI-filmmaking tutorial), received 2026-12-01. Paraphrased. Use for video-director, content-helper and any role drafting image/video generation prompts.

## The three mistakes that break AI characters

1. **Re-describing the character in every prompt.** Describe the character ONCE, fully: face (shape, eyes, beard, skin), build, age, clothing, signature details. Save that block and reuse it word for word. Every rewrite drifts the face.
2. **Describing the location inside the character sheet.** Keep the sheet on a plain grey background. No scenery, no mood, no story. Location belongs to the scene prompt, not the character prompt.
3. **Directing the scene vaguely.** Do not write "cinematic shot of him walking". Give the camera: lens (35mm, 85mm portrait), light (golden hour backlight, soft window light), and film stock / look (Kodak Portra warmth, high-contrast noir). The lens and light ARE the direction.

## The character sheet recipe

- One full character description block (face, build, clothing), plain grey background.
- Ask for many angles in one sheet: close-up, front, profile, back, full body. The reel's example used about 20 poses on one sheet.
- Reuse the sheet as the visual reference for every later scene; never regenerate the character from memory.

## Scene recipe

Scene prompt = saved character block + location + action + lens + light + film stock. Character words never change between scenes; only location, action, and camera change.

## Lens cheat sheet (added 2026-12-01, from owner's reel @OPENDIRECTOR.CO)

AI video models understand focal lengths better than "close-up". Prompt with millimeters:
- 24mm: wide shot, everything in frame, establishes the place.
- 50mm: natural eye-level look, conversations.
- 85mm: portrait, blurred background, face is the subject.
- 200mm: close-up even from far away, compressed background, detail shots.
Rule of thumb: more mm = closer-feeling shot. Combine with the scene recipe: character block + location + action + lens (in mm) + light + film stock.

## Shot-list prompting for action scenes (source: reel @DEEVIDAI, Seedance 2.5 Flash, 2026-12-01)

For action and multi-shot scenes, prompt like a director's shot list, not a paragraph:
1. INPUT: multi-view character reference sheets (3 views: front, side, back) so the model holds the same character across shots.
2. PROMPT: one TIMESTAMPED shot per line - time range, shot name in caps, camera angle and move, action: "2.6-3.6 RELEASE: rear-side medium, bow and enemy on one axis, arrow releases", "3.6-5.3 ACROSS TARMAC: high oblique rising to aerial wide".
3. Per shot, state what must NOT happen ("no early release", "no merged explosion") - negative constraints per shot kill the usual morphing errors.
Combines with the lens cheat sheet below: give the focal length per shot line.

## Lighting vocabulary: prompt by setup name (source: reel @AICENTURYSTUDIOS, 2026-12-01; all 24 names read from the reel)

Name the lighting setup in the prompt instead of describing light vaguely:
1. Rim light - light from behind edges the subject, separates from background
2. Low key - dark scene, single strong source, deep shadows
3. Moonlight - cool blue night light, soft direction
4. Flashlight - hard hand-held beam, narrow pool of light
5. Red emergency - red rotating/alarm light washes the scene
6. Lightning flash - instant full-scene white-blue blast
7. Split lighting - one half of the face lit, other half dark
8. Colored gels - strong colored light (neon red/blue/green)
9. Hard top light - harsh light straight from above, dark eye sockets
10. Direct flash - flat frontal on-camera flash look
11. Venetian blinds - striped light through blind slats
12. Sodium vapor - orange street-lamp light
13. Underlighting - light from below the face, horror/interrogation feel
14. Backlit silhouette - subject black against a bright background
15. Firelight - warm flickering orange light from a fire
16. Practicals only - only lights visible in the scene (lamps, screens)
17. Fluorescent - cold green-white tube light, office/institutional
18. Rembrandt - key light high to one side, small triangle of light on the far cheek
19. Dappled light - light broken into patches through leaves
20. Candlelight - warm close low light, faces fall off into dark
21. Clamshell - soft light from above and below, beauty/glamour, shadowless
22. Overcast soft light - big flat soft daylight, no hard shadows
23. High key - bright, even, low-contrast, cheerful
24. Golden hour - warm low sun just after sunrise or before sunset

Combine: focal length (lens cheat sheet) + lighting setup name + camera move per shot.

## "Open Higgsfield" kit - verification note (source: reel @KUNALTHINKS_AI, 2026-12-01)

VERDICT: REAL but the reel over-sells. The thing behind the "comment HIGGS" bait: github.com/mojomast/open-higgsfield-skills (94 stars, created 2026-10-30, NO clear license - paraphrase and cite only, never copy files). It is NOT a video model or a one-click studio: it is a pack of ~35 agent "skills" (markdown instructions + scripts) that orchestrate ComfyUI workflows on OPEN-WEIGHTS models (LTX-Video, FLUX Klein, Qwen, Wan). A video-director skill plans shots, other skills do camera control, lip-sync, upscale, subtitles, QC. There is also an official higgsfield-ai/skills repo (MIT, ~2.1k stars) but that one drives Higgsfield's own PAID API.

Honest capability limits for us:
- Our 2GB no-GPU sandbox CANNOT run it. Video models need a GPU.
- The kit's own google-colab-runner skill is the free path: it packages a job into a Colab notebook that installs ComfyUI, downloads open-weights models with the user's OWN Hugging Face token (some models are gated), renders, collects output. Colab FREE tier (T4, limited daily compute units) can carry light LTX-Video jobs at low resolution with patience; Wan-class models realistically need paid Colab.
- "37 skills" in the reel vs ~35 in the repo; the "comment HIGGS" step is engagement bait, the repo link is public without commenting.
- Use case if the owner wants AI video: plan shots here (shot-list pattern above), render on Colab free T4 with his HF token, expect minutes-per-clip at low res. Not wired in; needs his yes (HF token + gated model licenses).

## Remotion - the code-based motion graphics route (VERIFIED WORKING in our sandbox, 2026-12-02)

What it is: github.com/remotion-dev/remotion (77k stars, actively maintained). Videos written as React components, rendered frame-by-frame in headless Chrome and encoded with ffmpeg. No GPU, no video AI model, no paid API.

LICENSE (custom, read 2026-12-02): FREE for individuals, non-profits, and for-profit organizations with UP TO 3 EMPLOYEES - commercial use allowed, client work included. Our 1-person agency is clearly eligible. A Company License (paid) is required only for larger organizations. Edge case to state honestly: if we HAND OVER a Remotion project for a >3-employee client to run themselves, THEY would need their own license; if WE render and deliver the mp4, our eligibility covers the tool.

SANDBOX PROOF (real render, 2026-12-02): Node v22 + @remotion/cli installed in this sandbox, rendered a 60-frame 1280x720 h264 clip at --concurrency=1 in ~50 seconds, 2GB RAM held, output verified as real pixels. Math for quotes: roughly 25s of render time per 1s of 720p video, so a 15-second client intro at 720p takes about 6-8 minutes. 1080p and complex animations take longer; keep --concurrency=1 always (RAM).

Fit vs AI video models: this is OUR route for client intro/promo/explainer videos - deterministic, editable, brand-exact, no GPU, no per-render cost, license-clean. Use AI video models (Colab route) only when a client wants generated footage (faces, scenery) rather than motion graphics.

Limits: animated text/shapes/charts/images only - it does not generate realistic footage. Assets (photos, logos, music) must come from the client or licence-verified free sources. Long renders block the sandbox; run them as background jobs, not inside chat.

## AutoClip concept - long video to shorts (source: reel @MadeToScale; repo verified: artbyjazi/autoclip, MIT, ~620 stars, 2026-12-02)

What it does: long video in -> finds the best moments -> vertical 9:16 clips out, captions burned in, speaker-tracked. Local-first (Whisper transcription + Ollama picks highlights).
Honest fit for us: NOT installed. Whisper + Ollama on a 2GB sandbox is over the edge. The realistic free path for a client wanting shorts from a long video: ffmpeg scene-cut detection + Whisper tiny/base transcription (CPU, borderline on our RAM) -> pick segments -> ffmpeg crop to 9:16 + burn subtitles (ffmpeg subtitles filter). That pipeline needs no Ollama and no paid API. Only build it when a client pays for shorts; until then this is a concept note.

## Documentary pipeline pattern (from Cinematic Skill, 2026-12-02; see cinematic-skill.md)
research -> fact-check gate (drop unverified claims) -> script -> approved beat table -> voice first (timing.json) -> visuals timed to words -> free-licence assets with credits.md -> SFX/captions -> human approval gates. Our shot lists add per-shot lens/lighting; adopt their voice-timed beat table and fact-check gate.
