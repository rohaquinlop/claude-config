---
name: explainer-video
description: Make a short animated explainer video for a social post (LinkedIn, X) that shows how a software project is built — blocks that appear, connect, and get reused — rendered from an HTML page to MP4 with optional TTS narration. Use when the user wants a video, animation, or showcase clip of their code, repo, architecture, or project.
---

# Explainer video from code

The video is a deterministic HTML page. A script drives it frame by frame with Playwright and pipes the frames to ffmpeg. A worked example is in `reference/example.html`. The render script is `scripts/render.py`.

## What the user wants (hard rules)

- **Show, do not sell.** It shows what was built and how it works. No marketing tone, no hype words, no calls to buy.
- **No generic "AI" look.** No purple-blue gradients, glow, or stock palettes. Ask the user for a palette. A known theme (for example Catppuccin Macchiato) works well. Use a monospace font and a quiet dot-grid background.
- **Blocks that build up.** Each piece of the project is a block that flies in, connects to the pieces it uses, and is then reused by something bigger. The motion carries the story.
- **Tell why each piece exists.** For each block: what it is, why it had to exist, what it connects to. Do not tell the story as a commit history or as "I read the docs". That has no value to the viewer.
- **Facts come from the code.** Read the files before you put a name, type, number, or limit on screen. Never invent a feature.
- **Neutral voice in the video.** No first person ("I", "my") in on-screen text or narration. The user tells the personal story in the post text.
- **Credit.** Put a small watermark with the user's handle (for example `github.com/<user>`) on every frame. Ask for the handle.
- **End with where to go.** The last scene names the repo and where to start. If the narration says "the link is in the post", tell the user to put the link there.

## Format

- 1080×1350 (4:5) for LinkedIn feeds. 30 fps. H.264, `yuv420p`, `+faststart`.
- Feeds autoplay muted. On-screen captions must tell the whole story without sound. Narration is a bonus.
- Text at least 21px in blocks, 28px for captions. Keep 60px or more margins.
- About 60–110 s. Short scenes, one idea each.

## Page structure

Follow `reference/example.html`:

- `render(v)` draws the frame for video time `v`. It must have no timers and no `Date.now()`. The same `v` must always give the same frame.
- A world container with camera keyframes `[storyTime, scale, x, y]` for push-ins and pull-backs. Interpolate with easing.
- Blocks with a start time, a position, a fly-in offset, and an overshoot (outBack easing). Connections draw after both ends exist. A moving dot ("packet") shows one run step by step. Give it a z-index above the blocks.
- A header band above the world, so blocks do not show through during camera moves.
- Numbered captions ("01 …", "02 …") with a short title and one or two lines of text per scene.
- Narration segments `SEGS = [{a, rest, hold, say}]`. A scene runs from its `a` to the next scene's `a`, so transitions are inside a scene and never silent. `rest` is a still moment where a freeze can go. `hold` is the pause used only for a silent render. `say` is the spoken text.
- `setNarration(durs)` makes each scene last `clip + GAP` (0.5 s). It plays the scene's animation 0.8–1.6× faster or slower to fit, then freezes at `rest` for any time left. It builds piecewise-linear knots `[videoTime, storyTime]` and returns the cue times. `storyTime(v)` and `videoTime(s)` interpolate the knots. Expose `window.SEGS`, `window.setNarration`, `window.render`, `window.TOTAL`.
- Do not use fixed minimum holds with narration. They make dead air: the voice ends and the viewer waits for the next scene.
- Escape quotes in JS strings (`AI\'s`). One syntax error makes `window.TOTAL` undefined and the render fails.

## Narration

- Write the `say` text for the ear. Spell out acronyms with dots ("P.R.", "U.I.") so TTS reads the letters.
- Options, in the order the user preferred:
  1. **ElevenLabs** (`--tts elevenlabs --voice <voice_id>`). The key goes in `.env` as `ELEVENLABS_API_KEY`. Use `uv run --env-file .env`. Never print the key. A key with "Text to Speech: Access" and "Voices: Read" is enough. List the voices on the account with `GET /v2/voices`. Find library voices with `GET /v1/shared-voices?search=<name>`. Test one short clip before the full render. Check the plan's terms (attribution, commercial use) and tell the user.
  2. **macOS `say`** (`--voice "<Name>"`). Only Premium or Enhanced voices sound acceptable. The user must download them in System Settings → Accessibility → Spoken Content.
- Voice cloning and a recording of the user are also options. Ask. Do not assume.
- The mix uses `adelay` per clip, `amix`, then `loudnorm I=-16 TP=-1.5`, AAC 160k.

## Process

1. **Explore.** Read the project. List the pieces and how they connect. Note the real names and numbers.
2. **Ask.** Use the question tool, one decision at a time: palette, handle, length, voice.
3. **Build** the page from the example. Save it as `index.html` in a repo folder (for example `docs/<name>-video/`), with a copy of `scripts/render.py` next to it. The MP4 is written to that folder. If the project has no Playwright, run with `uv run --with playwright render.py` and install Chromium once with `uvx playwright install chromium`. Check single frames with `render.py --stills` (set `STILLS` to the video times to check) before you do a full render.
4. **Review rounds.** Ask the user first. Run two review rounds with a cheap model, then one validation pass with a strong model. Give each reviewer frames extracted at key times. Ask it for a short list of findings: style, design, information, pace, overlaps, clipped or hidden elements, text size. Fix the findings and report what you fixed or skipped and why.
5. **Render** in the background under `caffeinate -dis`. On a laptop that sleeps, Chromium stalls. The script retries screenshots and writes the MP4 only on success. A closed lid still stops it.
6. **Verify** before you call it done:
   - `ffprobe` the video and audio durations. The audio must end before the video.
   - `volumedetect`: mean about -16 dB.
   - `silencedetect=n=-40dB:d=0.9`: there must be no gaps longer than about 1 s. Report any with their times.
   - Extract frames at scene changes and look at them.
   - You cannot hear the audio. Ask the user to check pronunciation.
7. **Send** the MP4 to the user. Remove stills and temp files you made in the repo.

## Feedback the user gave (avoid these)

- v1 felt generic and like an ad. The palette looked "too AI".
- A "commit order" story and a "reading the docs" scene had no value.
- Overlaps: badges over block titles, chips cut off at the edge, blocks flying over other UI, off-center zoom, blocks clipped at the top after a push-in, the run dot hidden under blocks.
- First-person narration in a voice that is not the user's sounds odd.
- Silence after a clip, waiting for the next scene, feels slow. A voice at default speed felt rushed. Use ElevenLabs `voice_settings.speed` 0.9 and the clip-fitted timing above.

## Not in scope

- Do not write the post text unless asked. Offer it.
- Do not commit the video or the page unless asked.
