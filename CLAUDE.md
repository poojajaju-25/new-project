# OneAlpha Ventures video workspace

- Remotion project. Before writing video code, load the `remotion-best-practices` skill (`.claude/skills/`).
- Every composition is vertical **1080×1920 @ 30fps** unless the user asks otherwise. Register it in `src/Root.tsx`.
- Media lives in `public/` (footage/raw, footage/reference, brand, audio) and is loaded with `staticFile()`. Renders go to `exports/`.
- Use `src/brand.ts` colours and the components in `src/components/` (KineticText, AnimatedCaptions, MotionBackground).
- Fonts must be local files (`@remotion/fonts` + `public/`). Google Fonts fail in the cloud sandbox because Chromium doesn't trust the proxy's certificate.
- The render browser is configured in `remotion.config.ts` (it uses the preinstalled Chromium when Remotion can't download its own).
- After rendering, check frames with ffmpeg (contact sheet), then send the MP4 to the user, who watches it on an iPad.
