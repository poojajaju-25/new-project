---
name: onealpha-effects
description: OneAlpha Ventures video effects for vertical talking-head reels, standalone and close-up safe. 17 brand-styled effects (phone mockup, paper cut, UI world, chart grow, glass type, orbit, headline wall, vertigo, frame break, green screen, couch wall, zoom-through cut, cover story, checklist, doodle boil, digital zoom, pull-back reveal), 24 lighting looks (spotlight, backlight, neon, noir, golden hour, blue hour, rim light, silhouette and more) plus a logo watermark, chroma background and demo labels. Use when the user asks for any of these effects, for a lighting look or relighting, for OneAlpha-branded effects, or for an effects demo reel.
---

# OneAlpha effects

The user is not technical and watches on an iPad. Keep replies short, do the work, never ask them to run commands.

Everything here is our own code, built on open-licence parts only:
- MediaPipe models (Apache 2.0) for the person cut-out and face detection;
- OpenCV, NumPy, Pillow and ffmpeg;
- fonts under the SIL Open Font License, plus Permanent Marker under Apache 2.0.

Licence files are in `fonts/` and `models/`. It does not need, and must not load, any other effects skill.

## Setup (once)

`bash setup.sh` prints `READY`. It needs ffmpeg and Python 3.12; on Linux also `apt-get install -y libegl1 libgles2`.

## Run

```bash
.venv/bin/python oa_fx.py --list
.venv/bin/python oa_fx.py --plan plan.json in.mp4 check.png --still 4.5,9.2   # check frames first, and look at them
.venv/bin/python oa_fx.py --plan plan.json in.mp4 out.mp4                     # render, keeps the original audio
.venv/bin/python oa_fx.py checklist in.mp4 out.mp4 --start 3 --end 5 --opt title="Why OneAlpha" --text "Grade-A sheds|Near the port"
```

Plan format: `{"effects":[{"fx":"chart-grow","start":5.7,"end":7.6,"text":"LEASED AREA","to":"850K"}]}`.
- Effects run in list order: put `chroma-bg` first and `label` / `logo` last.
- Windows of 1.5 to 4 s work best.
- After rendering, make an ffmpeg contact sheet from the middle of each effect, then send the MP4.

## Effects

| fx | What it does | Options |
|---|---|---|
| `phone-mockup` | The video shrinks into a phone on a dark, crimson-lit backdrop, with reel icons and the handle | `text` (handle) |
| `paper-cut` | You become a paper sticker with a stop-motion wobble, on craft paper with torn crimson and black strips | `text` (2 lines with `\|`) |
| `ui-world` | Frosted widgets float round your head: a stat, a location, progress, a booking and a ring | `text`, `stat_label`, `place`, `place_sub`, `progress`, `progress_label`, `reply`, `ring`, `pill` |
| `chart-grow` | A frosted card under the chin: crimson bars grow, the number counts up | `text`, `from`, `to` (e.g. `850K`), `bars` (heights with `\|`), `color`, `room` |
| `glass-type` | A giant frosted-glass word behind you | `text` |
| `orbit` | Reel tiles circle your head: in front at the bottom, behind at the top | `images` (folder), `count`, `speed`, `size` |
| `headline-wall` | News cards pile up behind your head, then a crimson total pops in front | `text` (`headline::tag\|...`), `total`, `label`, `count` |
| `vertigo` | Dolly zoom: the room rushes in while you stay the same size | `zoom` |
| `frame-break` | The shot becomes a framed window and you break out of it | `text` (outline words with `\|`) |
| `green-screen` | Keys out the background (green screen or any wall) with a crimson wipe to a new place | `bg` (image or video), `focus_x` |
| `chroma-bg` | The same key without the wipe | `bg`, `focus_x` |
| `couch-wall` | Your reels fill the wall behind you; a frosted counter ticks up | `count`, `label`, `images`, `room` |
| `zoom-through` | Punches through your face into a b-roll shot and back out | `bg` |
| `cover-story` | Magazine cover: crimson masthead behind your head, cover lines beside you, barcode | `text`, `issue`, `lines` (with `\|`), `color`, `barcode`, `room` |
| `checklist` | A crimson title pill, then frosted pills pop in one by one, each ticked with a crimson check | `title`, `text` (items with `\|`), `room` |
| `doodle-boil` | A marker circle, an arrow, a label and sparkles that wobble like hand-drawn animation, never on the face | `text`, `color`, `room` |
| `digital-zoom` | A fast punch-in on the face with a little motion blur | `zoom`, `speed` |
| `pull-back` | The camera pulls back to reveal you on the big screen in a hall | `bg`, `focus_x`, `screen_y`, `text` |
| `lighting` | Relights the shot with one of 24 measured lighting looks: the wall and the person each get the reference's light | `look` (see below), `amount`, `title` (1 = show the look name), `text`, `num` (e.g. `01/24`), `fade` (0 = hard cut) |
| `logo` | The OneAlpha logo in the top-right safe zone | `logo` (path), `height` |
| `label` | A "01/17  NAME" pill near the bottom (for demo reels) | `text` (`01/17\|Name`) |

**Lighting looks** (`look=`), 24 looks measured from the reference reel the user chose (light maps in `looks/lighting24.npz`, rebuilt with `looks/build_lighting.py <reference.mp4>`): `spotlight`, `backlight`, `rim-light`, `rembrandt`, `butterfly`, `moonlight`, `flashlight`, `screen-light`, `hard-light`, `soft-light`, `golden-hour`, `blue-hour`, `neon`, `projector`, `top-light`, `side-light`, `fluorescent`, `incandescent`, `under-light`, `low-key`, `high-key`, `filtered`, `noir`, `silhouette`. Spanish names work too (`luz-dura`, `cenital`, `silueta`...). `amount` (0 to 1) softens a look. Back-to-back looks: set `fade` to 0. Demo plan: `examples/lighting-looks-plan.json`.

**Close-up safe.** `checklist`, `chart-grow`, `cover-story`, `couch-wall` and `doodle-boil` pull a tight shot back into a rounded card with a dark blurred surround, so text never lands on the face. `room` sets the face width as a fraction of the frame.

`orbit` and `couch-wall` use pictures from `images` (a folder of images or clips). Without one they use frames from the video itself.

## Brand (in `brand/`)

- **Colours:** Primary Crimson `#B5191D`, Slate Grey `#666666`, Crisp White `#FFFFFF`, Dark Frosted Glass `rgba(20, 23, 26, 0.8)`. The full list is in `brand/brand.json`, and `brand/brand.ts` has the same values for Remotion.
- **Fonts in the effects:** Unbounded for headings, Inter for body text, Anton for giant words, Instrument Serif Italic for cover lines, Space Mono for the issue line and Permanent Marker for doodles. They are all in `fonts/`.
- **Fonts for web pages:** `brand/web-fonts/` has the woff2 files.
- **Logo:** `brand/onealpha-logo.png` is temporary (keyed from the website). Replace it with the official file.
- **Reels safe zone:** keep text and the logo 220 px from the top, 380 px from the bottom and 70 px from the sides.

## Example

`examples/demo-17-plan.json` is the 17-effect demo, and `examples/build_base.sh` builds its test footage. Change the `bg` paths to your own pictures.
