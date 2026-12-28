---
name: toy-explainer-reel
description: Makes original vertical 9:16 comedy-explainer reels (45-90s) in a glossy 3D toy style, with Tagalog or Taglish narration, word-chunk captions, an underdog story and a true science or history fact in the middle. Use whenever the user wants a Facebook, TikTok or YouTube Shorts animation, a "history/science animation" reel, a reel "in this style", image and video prompts for one, or a Blender-rendered short, even if they only paste a reel link.
---

# Toy explainer reel

Someone gets laughed at or stuck, a real piece of engineering explains why they were right, and the last three seconds are a joke. The look is a realistic, sunlit or storm-lit world with simple toy-faced people in it. That contrast is what stops the scroll.

## Keep it original
Borrow technique (light, lens, pacing, structure). Invent the rest for every reel: topic, cast, names, costumes, vehicles, setting, dialogue and gags. If the user shares a reel, study it with `references/style-analysis.md`, then write a new story. Do not rebuild its characters or shots, or swap a few details on its plot. Copies get reports and reduced reach, and a page grows on its own recognizable cast.

## Workflow
1. **Fact.** Pick one true, checkable idea that can be shown in a single diagram. Verify names and dates.
2. **Beats.** Fill the table below, one line of narration each. Tagalog runs about 2.3 words per second; cut words before speeding up the voice.
3. **Cast.** Two people with opposite silhouettes. Write a locked description of each (shape, hair, coat color, one prop) and paste it unchanged into every prompt.
4. **Palette.** One dominant, one support, one hot accent reserved for the thing that matters. Give the diagram its own background color.
5. **Produce** by one of the routes below. Check a still of every shot before rendering or paying for video.
6. **Sound, captions, export.** Then watch a contact sheet and listen for clipped narration.

## Beats
| Share of runtime | Beat | Job |
|---|---|---|
| 0-12% | Hook | The problem is visible in the first second, already in motion |
| 12-35% | Stakes | Who suffers, or who mocks |
| 35-47% | Failure | The obvious fix goes wrong, physically and loudly |
| 47-68% | Explainer | Flat diagram, one moving change, plain words |
| 68-88% | Payoff | Same place as the hook, now working |
| 88-100% | Button | A small human joke caused by the success |

For business or human-interest stories, use `references/script-structure.md` instead of this table.

## Look
**Default: bright daylight with ink outlines.** Hard sun, blue sky with clouds, detailed street or shop, worn paint and brick, thick black outlines on people, flat graphic faces. `scripts/anim.py` is a full 88-second reel in this look (15 shots, bakery story). Make outlines as separate enlarged meshes that show back faces only; Blender's Solidify modifier turned the characters black. Send stills for approval before a long render, because a wrong look wastes the whole render.

- Vertical 9:16. Subject in the middle third; captions sit around 75-80% height, so keep faces above that.
- Materials do the work: brass, worn paint, wood grain, wet stone. Faces stay simple: dot eyes, thick brows, one mouth shape per emotion.
- One hard key light, a cooler or complementary rim, warm practical lamps in frame.
- Wide lens (24-35mm). The camera always moves: push in, crane or drift. Shake only on impact.
- Change framing every 2-6 seconds.

## Captions
2-4 words at a time, heavy sans, thick dark outline, small pop on entry, one consistent position. Break at punctuation.

## Production routes
**Blender (free).** `scripts/scene_example.py` is a full working reel; copy it and replace the sets, cast and `setf` shot logic. `pip install bpy` on Python 3.13, plus `libegl1`. Cycles on CPU, 540x960, 8 samples with denoising takes about 4s a frame on 4 cores. Rendering on twos (12 fps) halves the time and suits the toy look.
- Stills: `python scene.py still 3,8.5,13`
- Frames: `python scene.py seq 0 1200 2` (skips frames that already exist)

**Daylight reel (the default look).** Copy `anim.py`, `audio.py` and `finish.sh` into one work folder, then replace the sets, cast and shot list `SH`. It writes to that folder.
- One test still per shot: `python anim.py test 8,9`. Look at every shot before the full render.
- Full render, three workers in parallel: `RX=540 SPP=8 python anim.py seq K 3` for K = 0, 1, 2. Existing frames are skipped, so delete `fr/` after changing a scene. 1,056 frames took about 100 minutes on 4 cores.
- `python audio.py [voice_dir]` (voice files `01.wav`...`15.wav`), then `bash finish.sh`. Its on-screen sums and their times are written for the bakery story; edit them.
- Numbers on 3D props are too small on a phone. Repeat them as large on-screen text.

**AI image-to-video.** Generate one approved still per shot, then animate it. Prompt order: shot size and lens, locked character description, action, setting, light, materials, camera move, "no text in frame". Get a price and the user's OK first.

## Voice and sound
`scripts/post_example.py [voice_dir]` builds an original score, effects and `cap.ass`. With `A.wav`...`H.wav` in `voice_dir` it fits each line to its shot and ducks the music. Gemini TTS (Google AI Studio) works well for Tagalog; direct it with a short style note such as "masiglang kuwentista, may konting biro".

Export: `ffmpeg -framerate 12 -pattern_type glob -i 'fr/*.jpg' -i mix.wav -vf "scale=1080:1920:flags=lanczos,ass=cap.ass,fps=24" -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -shortest reel.mp4`
