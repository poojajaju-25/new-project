# OneAlpha Ventures video workspace

- Remotion project. Before writing video code, load the `remotion-best-practices` skill (`.claude/skills/`).
- Every composition is vertical **1080×1920 @ 30fps** unless the user asks otherwise. Register it in `src/Root.tsx`.
- Media lives in `public/` (footage/raw, footage/reference, brand, audio) and is loaded with `staticFile()`. Renders go to `exports/`.
- Brand: logo red `#AD1F28`, charcoal `#323231` / `#191919`, grey `#6D6D6D`, Unbounded headings + Inter body (from onealphaventures.com). Use `src/brand.ts` colours and the components in `src/components/` (KineticText, AnimatedCaptions, MotionBackground).
- Fonts must be local files (`@remotion/fonts` + `public/`). Google Fonts fail in the cloud sandbox because Chromium doesn't trust the proxy's certificate.
- Effects (`@remotion/effects`) need the `vulkan` GL renderer in the cloud (set in `remotion.config.ts`); `angle` and `swangle` render them blank. Shadow-type effects must wrap a transparent layer (text only), not a full opaque scene. See `src/effects-lab/` for working parameters.
- The render browser is configured in `remotion.config.ts` (it uses the preinstalled Chromium when Remotion can't download its own).
- After rendering, check frames with ffmpeg (contact sheet), then send the MP4 to the user, who watches it on an iPad.
