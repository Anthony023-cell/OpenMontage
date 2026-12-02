# Cloud Session Runbook — Meta Skill

Read this at the start of any OpenMontage session running in a **Claude Code cloud
container** (claude.ai/code, mobile, or any remote session behind the agent proxy).
It records what was learned the hard way on 2026-12-01 so the next run skips the
detours. It does **not** replace AGENT_GUIDE.md: pipelines, gates, director skills
and Layer 3 reading still apply. It only removes setup friction and known traps.

## 1. Setup (target: under 2 minutes)

If the `openmontage` cloud environment's setup script ran, everything below is
already installed — just verify with step 4. Otherwise:

```bash
make setup                                   # venv, requirements, remotion npm, piper, hyperframes, .env
.venv/bin/python -m pip install faster-whisper -r requirements-dev.txt   # transcriber + pytest
for v in en_US-lessac-medium en_US-hfc_male-medium; do
  .venv/bin/python -m piper.download_voices --download-dir ~/.piper/models $v
done
grep -q '^FAL_KEY=' .env || echo 'FAL_KEY=proxy-injected' >> .env   # see §2
export PATH="$PWD/.venv/bin:$PATH"           # piper_tts looks for the `piper` binary on PATH
export HF_HUB_DISABLE_XET=1                  # see §3
.venv/bin/python -c "from tools.tool_registry import registry; import json; registry.discover(); print(json.dumps(registry.provider_menu_summary()['composition_runtimes']))"
```

## 2. Credentials: never in chat, never in files

- **fal.ai (one key → ~17 tools: Kling, Nano Banana, ElevenLabs TTS/music, Wan, MiniMax…)**:
  the key lives as a *network secret* on the cloud environment (saved through
  `request_credential`, prefix `Key`) for `queue.fal.run`, `fal.run`, `rest.alpha.fal.ai`.
  The proxy injects it; tools only need `FAL_KEY` to be *present*, so `.env` holds the
  placeholder `FAL_KEY=proxy-injected`. On a local machine, put the real key in `.env` instead.
- fal's own device flow (`POST https://fal.ai/api/agent-connect`, user approves in browser)
  also works and writes the key straight into `.env` — use it when the user has no key yet.
- Same pattern for any other provider: `request_credential` for the API host + placeholder env var.

## 3. Network allowlist the workflows need

| Host | Why |
|---|---|
| `huggingface.co`, `us.aws.cdn.hf.co` (+ `cdn-lfs*.hf.co`, `cas-bridge.xethub.hf.co`) | Piper voices, faster-whisper models |
| `fal.ai` | docs + live pricing (`scripts/fal_price.py`) |
| `queue.fal.run`, `fal.run`, `rest.alpha.fal.ai` | fal API (allowed automatically by the credential) |
| `v3b.fal.media` | fal uploads / generated media downloads |
| `pixabay.com`, `cdn.pixabay.com` | free music (`pixabay_music`) |

- Hugging Face's Xet transfer protocol needs `cas-server.xethub.hf.co`; instead set
  `HF_HUB_DISABLE_XET=1` so downloads use the plain CDN path already allowed.
- **YouTube is not reachable** (video streams come from rotating `*.googlevideo.com`
  hosts that can't be allowlisted exactly). For reference videos use the user's **vidIQ
  connector**: `vidiq_get_videos_by_ids` (5 cr), `vidiq_video_transcript` (5 cr),
  `vidiq_video_watch` (25 cr, async → `vidiq_job_poll`). Tell the user the credit cost first.
- Remotion tries to download its own Chrome from `remotion.media` (blocked). Always pass the
  pre-installed browser: `remotion_browser_executable` (video_compose) or
  `--browser-executable=/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell`.

## 4. Known traps (and the fix)

| Symptom | Cause | Fix |
|---|---|---|
| `piper_tts` UNAVAILABLE though installed | `piper` binary not on PATH / no voice model | `export PATH=$PWD/.venv/bin:$PATH`; download voice (§1) |
| fal `403` with "User is locked. Reason: Exhausted balance" | no credits | user tops up at fal.ai/dashboard/usage-billing/credits. Don't retry. |
| fal `403` once, identical request succeeds right after | intermittent proxy credential pickup | resubmit **once**; refused submits are not billed. Tools now print fal's body. |
| Registry `estimate_cost` way too low | stale estimates | `scripts/fal_price.py <endpoint>` before quoting. Verified 2026-12-01: Kling v3 std $0.084/s audio-off ($0.126/s on — **fal default is ON**), Kling v2.1 std $0.28/5 s +$0.056/s, Nano Banana $0.0398/img, Nano Banana Pro $0.15/img, ElevenLabs v3 $0.10/1k chars, Hailuo-02 768p $0.045/s, Wan 2.2 720p $0.08/s |
| Kling v3 image-to-video ignores start frame / bills audio | fixed in `kling_video` (commit ab6cb32): sends `start_image_url`, accepts `generate_audio` | always pass `generate_audio: False` when the edit has its own narration/music |
| `video_compose` final_review says "subtitles not found" | captions are drawn in-composition (no SRT stream) | verify visually from sampled frames; not a real failure |
| final_review "transcript_comparison skipped" | no transcript passed | transcribe the render yourself (transcriber on final.mp4) and diff against the script |
| Piper peaks at 0 dBFS → AAC true-peak clipping | Piper normalizes to full scale | narration `volume 0.85` (≈ −1.4 dB) in the composition |
| ElevenLabs vocalizes `...` | ellipses aren't pauses for v2/v3 | punctuation / paragraph breaks only; keep ellipses for Piper |
| Explainer `hero_title` renders pink | default accent `#22D3EE`/theme | pass `accentColor` on the overlay |
| CinematicRenderer is fixed 1920×1080 | — | for 9:16 use the `Explainer` composition + `profile: "tiktok"` (passes `--width 1080 --height 1920`) |
| `write_checkpoint` PREREQUISITE VIOLATION | previous gated stage still `awaiting_human` | after each approval, write that stage `completed, human_approved=True` **before** the next stage |
| Image models add stray objects / duplicate characters | — | end prompts with "Only these characters; no other fruit/objects"; regenerate the one bad keyframe (cheap) before spending on clips |

## 5. Fast paths that worked

### A. Narrated explainer, zero-cost, custom-built (Black Holes, 63 s)
`animated-explainer` pipeline → research (~11 web searches) → proposal → script (~150 words/60 s)
→ scene plan → **atelier Remotion**: `python scripts/scaffold_atelier_project.py <slug>`, write
`art-direction.md`, hand-author `Composition.tsx`, put narration WAVs in `projects/<slug>/public/`.
Timeline: lay sections end to end (lead 0.5 s, gap 0.22 s, tail 0.9 s) and anchor scene cuts to
spoken words. Captions: `scripts/align_captions.py`. Stills for the assets gate: `npx remotion
still … --browser-executable=…`. Render: `video_compose` `operation=render`,
`composition_mode=atelier`, `bespoke.entry/props_path/public_dir`. ~80 s render.

### B. AI-clip story short, 9:16 (The Last Banana, 60 s, $5.49)
`cinematic` pipeline. Character consistency recipe:
1. One reference still per character (`gemini_fal_image`, model `gemini-nano-banana-2.1`, 1:1),
   character bible repeated **verbatim** in every prompt; no limbs makes AI characters steadier.
2. One keyframe per shot (9:16) with `image_paths=[refs…, kf-1]` so later shots inherit the set.
3. Review the keyframe contact sheet; fix bad ones ($0.04) before clips ($0.84).
4. Clips: `video_selector` with `preferred_tool=kling_video`, `operation=image_to_video`,
   `model_variant=v3/standard`, `reference_image_path=kf-N.png`, `duration="10"`,
   `aspect_ratio="9:16"`, `generate_audio=False`. Run sequentially in the background, stop on
   first failure. Queue time varied 2.5–10 min per clip.
5. Narration: `fal_elevenlabs_tts`, voice samples first (3 voices ≈ $0.03), then per section.
   Mix sections into one track with `audio_mixer` `operation=mix` at shot offsets (Explainer
   takes a single narration file).
6. Music: `pixabay_music` (free); measure LUFS of voice vs music and set music volume so it sits
   ~12 dB under (0.2 when the track is ~1.5 dB hotter than the voice).
7. Render props = canonical edit_decisions + `captions` (from `align_captions.py`), `captionStyle`
   `{wordsPerPage:4,fontSize:64,bottomOffset:360}`, `captionProps.highlightColor`,
   `audio.narration.src`, `audio.music{src,volume,fadeInSeconds,fadeOutSeconds}`, `overlays`
   (hero_title with `accentColor`), `tailPaddingSeconds`. `video_compose` `operation=render`,
   `profile=tiktok`, browser executable. ~6 min render.

### C. NASA news shorts series (Voyager, Teghaza; ~$0.06 each, ~1 min render)
`animated-explainer` pipeline, 9:16, Remotion atelier, Brian (ElevenLabs via fal), Pixabay ambient.
Reference images: `projects/nasa-refs/refs/` (people removed). **Check each image's credit**
— NASA/JPL-Caltech is fine; photographer/museum credits (e.g. Teghaza whole-rock photo,
© Darryl Pitt) are not; draw the subject in code instead.
1. Research (pipeline minimum, standard mode) → proposal (3 concepts, defaults stated) →
   script with an "On screen" column; user may approve the shot plan with the script
   (log `approval_policy`).
2. `scripts/short_assets.py <id> --music-query "..." [--say Word=Spoken]` (skips music any other project already uses; `--allow-repeat` to disable). For a longer cut of an existing short, `--music-from <short-id>` reuses the short's track; if that track is shorter than the new runtime, use `--music-query ... --music-min <seconds>` instead
3. `python scripts/scaffold_atelier_project.py <id>`; write `art-direction.md` and
   `Composition.tsx` (copy `scripts/templates/atelier_short_9x16.tsx` as the mechanics base: Stars, Label,
   Captions, MusicBed, narration at `volume={0.85}`; replace the six scene components).
4. `python scripts/atelier_snapshots.py <id> --composition-id <Id>` (auto-uses the container browser) → one contact sheet → fix → assets gate.
5. `scripts/render_short.py <id>` (render + LUFS/peak + transcript + frames + reports).
Start each story in a **fresh session** to keep context small.

## 6. Lean mode (default — the user asked for less usage)

Agent usage:
- Trust this runbook instead of re-deriving it: don't re-read tool source, schemas or long
  skills already summarized here; read only the director skill section for the current stage
  (grep the headings, then `sed -n` the part you need).
- Research: the pipeline minimum of searches (8–10), `standard` mode only; skip "extended".
- Reuse scripts (`scripts/align_captions.py`, `scripts/fal_price.py`, the §5 recipes) instead of
  writing long inline Python. Keep tool output short (`| tail`, `grep`).
- Review visuals with ONE contact sheet per batch (ffmpeg `tile`/`hstack`), not one image read
  per frame.
- Check risky visuals with a single `remotion still` before a full render (e.g. title colors)
  — a re-render costs ~6 min.
- Short status messages; no restating plans the user already approved.

User spend:
- Quote live prices first (`scripts/fal_price.py`), offer the cheapest path that meets the
  brief, and default to: Nano Banana (not Pro), Kling v2.1 standard or 5 s clips when the user
  has no stated model, `generate_audio=False`, Pixabay before generated music, Piper or
  ElevenLabs (~$0.01/line) for voice.
- Sample once, then batch; regenerate cheap keyframes, never expensive clips, to fix framing.
- vidIQ: transcript + metadata (10 credits) first; the 25-credit visual watch only when the
  look matters.

## 7. Ask fewer round-trips (gates stay binding)

Gates are per-stage and binding — never skip them. But bundle each gate's questions into one
message with a recommended default for each, so the user can answer "go with your picks".
Typical decisions to pre-bundle at proposal: concept, render runtime (present both), composition
mode, aspect ratio, voice provider, music source, budget path (with live prices from §4).
