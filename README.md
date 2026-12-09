# OneAlpha Ventures — AI Video Studio

A [Remotion](https://www.remotion.dev) workspace for making vertical social videos (Reels / Shorts / TikTok) with Claude Code.

| Setting | Value |
|---|---|
| Resolution | 1080 × 1920 (9:16 vertical) |
| Frame rate | 30 fps |
| Output | H.264 MP4, CRF 18 (plays on iPhone / iPad / Safari) |
| Remotion | 4.0.549 |

## Brand

Sampled from the official logo and onealphaventures.com:

| Token | Hex | Use |
|---|---|---|
| primary | `#AD1F28` | logo red: highlights, caption pill, accents |
| primaryLight | `#D23A43` | highlighted headline words, glows |
| background | `#191919` | near-black base |
| surface | `#323231` | charcoal panels |
| wordmark | `#6D6D6D` | logo wordmark grey, grid lines |
| text / offWhite / muted | `#FFFFFF` / `#FAFAFA` / `#E5E5E5` | text |

Fonts: **Unbounded** (headings, as on the website) and **Inter** (captions, body). Both are bundled in `public/fonts/`.
Add the transparent logo PNG/SVG to `public/brand/logos/`.

## Folder layout

```
public/                  ← everything a video uses (load with staticFile('footage/raw/clip.mp4'))
  footage/raw/           raw camera / screen footage
  footage/reference/     reference videos to match style or pacing
  brand/logos/           OneAlpha logos (SVG / PNG with transparency preferred)
  brand/fonts/           official brand fonts (.woff2 / .ttf / .otf)
  audio/music/           music beds
  audio/sfx/             whooshes, hits, risers
  audio/voiceover/       VO recordings
  fonts/                 bundled fonts (Unbounded headings, Inter body)
exports/                 finished MP4 renders
src/
  Root.tsx               composition registry (all 1080×1920 @ 30fps)
  brand.ts               brand colours + video constants
  fonts.ts               font loading (local, no network needed)
  components/
    KineticText.tsx      kinetic typography (staggered spring / blur word reveal)
    AnimatedCaptions.tsx animated word-highlight captions (@remotion/captions)
    MotionBackground.tsx motion-graphics background + progress bar
  scenes/                scene components
  TestVideo.tsx          5-second smoke test (uses all of the above + a clock-wipe transition)
.claude/skills/          official Remotion Agent Skills (remotion-dev/skills)
```

## Capabilities

- **Kinetic typography** — `<KineticText>`; per-word spring, rotate, blur and highlight colour.
- **Animated captions** — `<AnimatedCaptions>` takes `Caption[]` (from Whisper transcription or `parseSrt()`), pages them and highlights the active word.
- **Cinematic transitions** — `@remotion/transitions`: fade, slide, wipe, clock-wipe, iris, flip, cube, cross-zoom, zoom-blur, film-burn, dissolve, light leaks and more.
- **Motion graphics** — `@remotion/shapes`, `@remotion/paths`, `@remotion/effects` (glow, vignette, light leak, chromatic aberration, LUT colour grading, …).
- **Media** — `@remotion/media` `<Video>` / `<Audio>` for footage, trimming, speed and volume.

## Effects lab

`src/effects-lab/EffectsShowcase.tsx` (composition `EffectsShowcase`, 24 s) demos 12 effects in brand style:
Glow, Chromatic Aberration, Zoom Blur, Shine, Light Leak, Pixel Dissolve, Wave, Halftone, Film Burn,
Long Shadows, Cinematic Grade (vignette + grain), Starburst. Each entry shows the exact parameters to copy.

Effects use WebGL/WebGPU. `remotion.config.ts` defaults to the `vulkan` renderer, which works on GPU-less
cloud machines. On a machine with a GPU, `REMOTION_GL=angle npm run render ...` is faster. Effect-heavy
renders are slow in the cloud (~20 s of render time per second of video).

## Commands

```bash
npm install                 # first time only
npm run studio              # interactive preview/editor (desktop browser)
npm run render:test         # renders exports/test-video.mp4
npx remotion render src/index.ts EffectsShowcase exports/effects-showcase.mp4
npx remotion render src/index.ts <CompositionId> exports/<name>.mp4
npm run typecheck
```

FFmpeg is bundled with Remotion; a system `ffmpeg` is only needed for ad-hoc clip prep (trimming, transcoding, silence detection).

## Previewing and downloading on an iPad

Remotion Studio is a desktop web app and the cloud session has no public URL, so on an iPad you preview the **rendered MP4**:

1. **In the Claude app** — Claude sends each render to the conversation as a file. Tap it to play, then use the share button → **Save Video** (Photos) or **Save to Files**.
2. **From GitHub in Safari** — open the repository, switch to the `claude/...` branch, open `exports/test-video.mp4` and tap **View raw**. Safari plays it inline; tap the share icon → **Save to Files** or **Save Video**. (The GitHub mobile app does not play videos; use Safari.)

Note the GitHub size limits: 100 MB per file through git, 25 MB per file when uploading through the GitHub website. Large raw footage is better shared with Claude directly or through cloud storage than committed.

## Licence

Remotion is free for individuals and companies with **up to 3 employees**. Larger companies need a paid company licence. See https://www.remotion.dev/docs/license.
