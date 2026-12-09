// OneAlpha Ventures — Remotion render configuration
// Vertical 1080x1920 @ 30fps is set per-composition in src/Root.tsx.
import {Config} from '@remotion/cli/config';

Config.setVideoImageFormat('jpeg');
Config.setJpegQuality(90);
Config.setCodec('h264');
Config.setPixelFormat('yuv420p'); // plays on iPad / iPhone / Safari
Config.setCrf(18); // high quality for social uploads
Config.setOverwriteOutput(true);
Config.setPublicDir('public');
// WebGL/WebGPU for @remotion/effects. 'vulkan' works on GPU-less cloud machines (software Vulkan);
// on a Mac or a machine with a GPU, 'angle' is usually faster.
Config.setChromiumOpenGlRenderer((process.env.REMOTION_GL as 'angle' | 'vulkan' | undefined) ?? 'vulkan');

// Cloud sandbox: remotion.media (browser download host) is blocked, so reuse the
// preinstalled headless Chromium when present. On a normal machine this is skipped
// and Remotion downloads its own browser automatically.
import fs from 'node:fs';
const SANDBOX_CHROME = '/opt/pw-browsers/chromium_headless_shell';
const browser = process.env.REMOTION_BROWSER ?? (fs.existsSync(SANDBOX_CHROME) ? SANDBOX_CHROME : null);
if (browser) {
	Config.setBrowserExecutable(browser);
}
