# kb-ai-video
Use when: reference for ai video (copied from our own verified knowledge note roles/knowledge/ai-video.md; where it says SKIP, REAL-but-paid or needs keys, that tool is NOT installed and only the idea applies).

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
11. Venetian blinds - striped light through blind 