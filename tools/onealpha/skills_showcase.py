#!/usr/bin/env python3
"""Renders a vertical OneAlpha video that walks through every skill set up in this workspace.

    tools/onealpha/oa_fx/.venv/bin/python tools/onealpha/skills_showcase.py exports/onealpha-skills-showcase.mp4
"""
import json, math, os, subprocess, sys

import numpy as np
import cv2
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(HERE, 'oa_fx'))
from engine import (Frame, label, label_fit, rounded, with_shadow, paste, paste_center, font, clamp, smooth, out3, overshoot, lerp,
                    CRIMSON, CRIMSON_LIGHT, SLATE, WHITE, GLASS, CHARCOAL, SURFACE)

W, H, FPS = 1080, 1920, 30
DEMO = os.path.join(REPO, 'exports', 'onealpha-17-effects-demo.mp4')
TALK = os.path.join(REPO, 'public', 'projects', 'pipeline-test', 'talk.mp4')
RAW = os.path.join(REPO, 'public', 'footage', 'raw', 'test-speaker.mp4')
LOGO = os.path.join(REPO, 'references', 'onealpha-logo.png')
MUSIC = os.path.expanduser('~/.claude/skills/ghost-editor/library/music/infinity.mp3')

INTRO, SCENE, OUTRO = 3.0, 4.2, 4.5

SKILLS = [
    ('onealpha-effects', 'OneAlpha effects add-on', '17 reel effects in your crimson and frosted-glass style. Close-up safe, commercial-safe.', 'BUILT FOR ONEALPHA', 'effects'),
    ('demo', 'The 17-effect demo reel', 'Every effect labelled 01/17 to 17/17, so you can pick your favourites.', 'BUILT FOR ONEALPHA', 'grid'),
    ('template', 'OneAlpha reel template', 'Silence cuts, hook title, B-roll cards, checklist pills, kinetic numbers, logo end card.', 'BUILT · FIRST TEST NEXT', 'template'),
    ('brand', 'Brand kit', 'Your colours, fonts and logo, ready for every video.', 'BUILT FOR ONEALPHA', 'brand'),
    ('ghost', 'ghost-editor', 'Raw talking clip to finished reel: best takes, trimmed pauses, captions, music.', 'OPEN SOURCE · MIT', 'ghost'),
    ('shorts', 'shorts', 'Cuts long videos (talks, podcasts) into short vertical clips.', 'OPEN SOURCE · MIT', 'shorts'),
    ('ffmpeg', 'ffmpeg-skill', 'Cut, join, resize to 9:16, fix sound levels, export.', 'OPEN SOURCE · MIT', 'ffmpeg'),
    ('remotion', 'Remotion skills', '14 guides for animated, code-built video.', 'LICENCE CHECK NEEDED', 'remotion'),
    ('openmontage', 'OpenMontage', 'A large AI video toolkit. Installed with no paid keys.', 'OPEN SOURCE', 'openmontage'),
    ('whisper', 'Local Whisper', 'Turns speech into words with exact timings, for captions.', 'RUNS LOCALLY · FREE', 'whisper'),
]
TODO = ['onealpha-editor master skill', 'Save setup for new sessions', 'Remotion: licence or rebuild', 'Your real clip + official logo']

# ---------- shared pieces ----------
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
BASE = np.float32(CHARCOAL) / 255 * (1 - yy[..., None] / H * 0.35)


def background(t):
    gx, gy = W * (0.5 + 0.25 * math.sin(t * 0.5)), H * (0.42 + 0.08 * math.cos(t * 0.37))
    g = np.exp(-(((xx - gx) / (W * 0.75)) ** 2 + ((yy - gy) / (H * 0.38)) ** 2))[..., None]
    return np.clip(BASE + g * np.float32(CRIMSON) / 255 * 0.42, 0, 1)


def wrap(text, kind, size, max_w):
    f = font(kind, size); lines, cur = [], ''
    for w in text.split():
        test = (cur + ' ' + w).strip()
        if f.getlength(test) > max_w and cur: lines.append(cur); cur = w
        else: cur = test
    return lines + [cur]


def text_block(lines, kind, size, color, gap=1.18):
    ims = [label(l, size, kind, color) for l in lines]
    h = int(sum(i.height for i in ims) * gap / 1.0 * 0.86) + 10
    out = Image.new('RGBA', (max(i.width for i in ims), h), (0, 0, 0, 0)); y = 0
    for i in ims: out.alpha_composite(i, (0, int(y))); y += i.height * 0.86 * gap
    return out


def pill(text, kind, size, fg, bg, pad=22):
    t = label(text, size, kind, fg); w, h = t.width + 2 * pad, t.height + 8
    p = rounded(w, h, h / 2, bg); p.alpha_composite(t, (pad, 4)); return p


_logo = Image.open(LOGO).convert('RGBA')
def logo(h): return _logo.resize((int(_logo.width * h / _logo.height), int(h)), Image.LANCZOS)


class Clip:
    """Random-access frames from a video, cached."""
    def __init__(self, path): self.cap = cv2.VideoCapture(path); self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 30; self.n = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT)); self.memo = {}; self.pos = -1
    def at(self, t):
        i = int(clamp(t * self.fps, 0, self.n - 1))
        if i not in self.memo:
            if i != self.pos + 1: self.cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            ok, fr = self.cap.read(); self.pos = i
            self.memo[i] = Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)) if ok else Image.new('RGB', (W, H))
        return self.memo[i]


def card_of(img, w, h, r=40):
    s = max(w / img.width, h / img.height); im = img.resize((int(img.width * s) + 1, int(img.height * s) + 1), Image.BILINEAR)
    l, t = (im.width - w) // 2, (im.height - h) // 2; im = im.crop((l, t, l + w, t + h)).convert('RGBA')
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], r, fill=255); im.putalpha(m)
    ImageDraw.Draw(im).rounded_rectangle([1, 1, w - 2, h - 2], r, outline=(255, 255, 255, 50), width=3)
    return im


def glass_panel(w, h, r=36, alpha=205):
    return rounded(w, h, r, GLASS + (alpha,), outline=(255, 255, 255, 36), width=2)


# ---------- visuals (area: x 70..1010, y 700..1500) ----------
VX, VY, VW, VH = 70, 700, 940, 800
demo, talk, raw = Clip(DEMO), Clip(TALK), Clip(RAW)
EFFECT_STARTS = [i * 1.9 + 0.9 for i in range(17)]


def v_effects(f, lt):
    k = min(16, int(lt / 0.36)); src = EFFECT_STARTS[(k * 3) % 17] + (lt % 0.36)
    w, h = 450, 800
    paste_center(f, with_shadow(card_of(demo.at(src), w, h, 46), 30, 18, 0.6), W / 2, VY + VH / 2, lerp(0.85, 1, overshoot(lt / 0.4)), 0, clamp(lt / 0.15))


def v_grid(f, lt):
    cw, ch, g = 290, 515 * 0.5, 0
    cw, ch = 290, 250
    for n in range(9):
        r, c = divmod(n, 3); t0 = 0.08 * n
        if lt < t0: continue
        im = j_keep(('g', n), lambda n=n: card_of(demo.at(EFFECT_STARTS[n * 2 % 17] + 0.4), 290, 252, 24))
        paste_center(f, with_shadow(im, 12, 8, 0.5), VX + 160 + c * 310, VY + 140 + r * 270, lerp(0.6, 1, overshoot((lt - t0) / 0.3)), 0, clamp((lt - t0) / 0.1))


def v_template(f, lt):
    base = card_of(talk.at(lt % 5.6), 450, 800, 46)
    over = Image.new('RGBA', base.size, (0, 0, 0, 0))
    hook = label_fit('SCALE FASTER', 400, 'head9', 110, color=WHITE, shadow=6)
    over.alpha_composite(hook, ((450 - hook.width) // 2, 120))
    words = json.load(open(os.path.join(REPO, 'public', 'projects', 'pipeline-test', 'captions.json')))
    now = [c for c in words if c['startMs'] <= (lt % 5.6) * 1000 < max(c['endMs'], c['startMs'] + 250)]
    if now:
        p = pill(now[0]['text'].strip(), 'bodyx', 34, WHITE, CRIMSON + (255,)); over.alpha_composite(p, ((450 - p.width) // 2, 620))
    if lt > 1.2:
        num = label(f"{int(850 * out3((lt - 1.2) / 1.2))}K", 70, 'head9', WHITE, shadow=6); over.alpha_composite(num, (30, 470))
    base.alpha_composite(over)
    lg = logo(24); base.alpha_composite(lg, (450 - lg.width - 24, 30))
    paste_center(f, with_shadow(base, 30, 18, 0.6), W / 2, VY + VH / 2, lerp(0.85, 1, overshoot(lt / 0.4)), 0, clamp(lt / 0.15))


def v_brand(f, lt):
    sw = [('#B5191D', 'Primary Crimson', CRIMSON), ('#666666', 'Slate Grey', SLATE), ('#FFFFFF', 'Crisp White', WHITE), ('rgba 20,23,26,.8', 'Dark Frosted Glass', GLASS)]
    for n, (code, name, col) in enumerate(sw):
        t0 = 0.1 * n
        if lt < t0: continue
        p = rounded(440, 170, 30, col + (255,), outline=(255, 255, 255, 60), width=2)
        fg = INK if col == WHITE else WHITE
        p.alpha_composite(label(name, 30, 'bodyx', fg), (26, 30)); p.alpha_composite(label(code, 26, 'mono', fg), (26, 100))
        r, c = divmod(n, 2)
        paste_center(f, with_shadow(p, 14, 8, 0.5), VX + 235 + c * 470, VY + 100 + r * 200, lerp(0.6, 1, overshoot((lt - t0) / 0.3)), 0, clamp((lt - t0) / 0.1))
    if lt > 0.5:
        a = clamp((lt - 0.5) / 0.2)
        paste_center(f, label('Unbounded — headings', 46, 'head', WHITE), W / 2, VY + 500, alpha=a)
        paste_center(f, label('Inter — body text', 44, 'bodyb', (210, 210, 214)), W / 2, VY + 580, alpha=a)
    if lt > 0.8: paste_center(f, logo(90), W / 2, VY + 720, lerp(0.6, 1, overshoot((lt - 0.8) / 0.3)), 0, clamp((lt - 0.8) / 0.15))


INK = (24, 24, 26)
_wave = None
def waveform():
    global _wave
    if _wave is None:
        pcm = subprocess.run(['ffmpeg', '-v', 'error', '-i', RAW, '-ac', '1', '-ar', '8000', '-f', 's16le', '-'], capture_output=True).stdout
        a = np.abs(np.frombuffer(pcm, np.int16).astype(np.float32)); n = 120
        _wave = np.array([c.max() for c in np.array_split(a, n)]); _wave /= _wave.max() + 1e-6
    return _wave


def v_ghost(f, lt):
    wv = waveform(); n = len(wv); quiet = wv < 0.12
    collapse = smooth((lt - 1.4) / 1.2)
    widths = np.where(quiet, lerp(1, 0.0, collapse), 1.0); total = widths.sum(); unit = 860 / total
    panel = glass_panel(940, 420); d = ImageDraw.Draw(panel); x = 40; mid = 210
    for i in range(n):
        w = widths[i] * unit
        if w > 0.3:
            h = max(6, wv[i] * 300); col = (CRIMSON + (160,)) if quiet[i] else (WHITE + (255,))
            d.rounded_rectangle([x, mid - h / 2, x + max(2, w * 0.7), mid + h / 2], 3, fill=col)
        x += w
    paste_center(f, with_shadow(panel, 18, 10, 0.5), W / 2, VY + 260, alpha=clamp(lt / 0.15))
    t = 'pauses found' if lt < 1.4 else 'pauses cut'
    paste_center(f, pill(t, 'bodyx', 36, WHITE, CRIMSON + (255,)), W / 2, VY + 560, alpha=clamp(lt / 0.2))
    paste_center(f, label(f"{15.0 - 9.3 * collapse:.1f} s", 80, 'head9', WHITE), W / 2, VY + 690, alpha=clamp(lt / 0.2))


def v_shorts(f, lt):
    bar = glass_panel(940, 90, 45); d = ImageDraw.Draw(bar)
    segs = [(0.08, 0.2), (0.42, 0.55), (0.74, 0.86)]
    for a, b in segs: d.rounded_rectangle([20 + a * 900, 18, 20 + b * 900, 72], 20, fill=CRIMSON + (255,))
    paste_center(f, bar, W / 2, VY + 60, alpha=clamp(lt / 0.15))
    paste_center(f, label('one long video', 32, 'bodyb', (200, 200, 205)), W / 2, VY + 150, alpha=clamp(lt / 0.15))
    for n, (a, b) in enumerate(segs):
        t0 = 0.6 + 0.25 * n
        if lt < t0: continue
        q = out3((lt - t0) / 0.5); sx = 70 + (a + b) / 2 * 900; tx = W / 2 + (n - 1) * 310
        im = j_keep(('s', n), lambda n=n: card_of(demo.at(EFFECT_STARTS[(n * 5 + 2) % 17] + 0.6), 260, 462, 30))
        paste_center(f, with_shadow(im, 14, 8, 0.5), lerp(sx, tx, q), lerp(VY + 60, VY + 480, q), lerp(0.2, 1, q), 0, clamp((lt - t0) / 0.1))


def v_ffmpeg(f, lt):
    cmds = ['$ ffmpeg -i raw.mov -vf crop=9:16 reel.mp4', '$ silenceremove  >0.1 s', '$ loudnorm  -14 LUFS', '$ concat  clip1 + clip2 + clip3', '✓ exported  1080×1920  30 fps']
    panel = glass_panel(940, 640, 30, 235); d = ImageDraw.Draw(panel)
    for c, x in zip((CRIMSON, (230, 160, 40), (60, 180, 90)), (40, 80, 120)): d.ellipse([x - 12, 30, x + 12, 54], fill=c + (255,))
    chars = int(lt * 55); y = 100
    for line in cmds:
        if chars <= 0: break
        shown = line[:chars]; chars -= len(line) + 6
        col = (90, 220, 120, 255) if line.startswith('✓') else (235, 235, 238, 255)
        d.text((40, y), shown.replace('✓', '>'), font=font('mono', 32), fill=col); y += 96
    paste_center(f, with_shadow(panel, 20, 12, 0.5), W / 2, VY + 380, alpha=clamp(lt / 0.15))


def v_remotion(f, lt):
    names = ['best-practices', 'captions', 'create', 'docs', 'elements', 'interactivity', 'license', 'maps', 'markup', 'multimedia', 'render', 'saas', 'studio', 'upgrade']
    for n, nm in enumerate(names):
        t0 = 0.07 * n
        if lt < t0: continue
        r, c = divmod(n, 2)
        p = pill(nm, 'bodyb', 34, WHITE, (GLASS + (220,)) if n else (CRIMSON + (255,)), 26)
        paste_center(f, p, VX + 235 + c * 470, VY + 50 + r * 108, lerp(0.6, 1, overshoot((lt - t0) / 0.3)), 0, clamp((lt - t0) / 0.1))


def v_openmontage(f, lt):
    tools = [('Script', 'plan the video'), ('Voice', 'free local voices'), ('Compose', 'scenes and timing'), ('Render', 'finished video')]
    for n, (a, b) in enumerate(tools):
        t0 = 0.15 * n
        if lt < t0: continue
        p = glass_panel(820, 150, 34); d = ImageDraw.Draw(p)
        d.ellipse([30, 35, 110, 115], fill=CRIMSON + (255,)); d.text((70, 75), str(n + 1), font=font('head', 40), fill=(255, 255, 255, 255), anchor='mm')
        d.text((140, 52), a, font=font('head', 40), fill=(255, 255, 255, 255), anchor='lm'); d.text((140, 108), b, font=font('body', 30), fill=(200, 200, 205, 255), anchor='lm')
        paste_center(f, with_shadow(p, 14, 8, 0.5), W / 2 - (1 - out3((lt - t0) / 0.35)) * 80, VY + 90 + n * 185, alpha=clamp((lt - t0) / 0.12))


def v_whisper(f, lt):
    words = json.load(open(os.path.join(REPO, 'public', 'projects', 'pipeline-test', 'captions.json')))
    t = lt * 1000 * 1.25
    panel = glass_panel(940, 560, 36); d = ImageDraw.Draw(panel)
    x, y = 40, 50
    for c in words:
        w = c['text'].strip(); fnt = font('bodyx', 46); wl = fnt.getlength(w + ' ')
        if x + wl > 900: x, y = 40, y + 74
        if c['startMs'] > t: break
        active = c['startMs'] <= t < c['endMs'] + 200
        if active: d.rounded_rectangle([x - 10, y - 6, x + fnt.getlength(w) + 10, y + 60], 14, fill=CRIMSON + (255,))
        d.text((x, y), w, font=fnt, fill=(255, 255, 255, 255)); x += wl
    d.text((40, 480), f"{t / 1000:4.2f} s", font=font('mono', 34), fill=(180, 180, 186, 255))
    paste_center(f, with_shadow(panel, 18, 10, 0.5), W / 2, VY + 300, alpha=clamp(lt / 0.15))


VIS = dict(effects=v_effects, grid=v_grid, template=v_template, brand=v_brand, ghost=v_ghost, shorts=v_shorts, ffmpeg=v_ffmpeg,
           remotion=v_remotion, openmontage=v_openmontage, whisper=v_whisper)
_memo = {}
def j_keep(k, fn):
    if k not in _memo: _memo[k] = fn()
    return _memo[k]


# ---------- scenes ----------
def scene_intro(f, lt):
    a = clamp(lt / 0.2) * clamp((INTRO - lt) / 0.25)
    paste_center(f, logo(70), W / 2, 330, lerp(0.7, 1, overshoot(lt / 0.4)), 0, a)
    l1 = j_keep('i1', lambda: label_fit('EVERY SKILL', 940, 'head9', 150, color=WHITE))
    l2 = j_keep('i2', lambda: label_fit('I SET UP', 940, 'head9', 150, color=CRIMSON_LIGHT))
    l3 = j_keep('i3', lambda: label_fit('FOR ONEALPHA', 940, 'head9', 150, color=WHITE))
    for n, im in enumerate((l1, l2, l3)):
        q = out3((lt - 0.15 - 0.12 * n) / 0.4)
        paste_center(f, im, W / 2, 760 + n * 175 + (1 - q) * 80, alpha=a * clamp((lt - 0.15 - 0.12 * n) / 0.15))
    if lt > 0.8:
        paste_center(f, pill('10 skills  ·  built + installed', 'bodyb', 38, WHITE, GLASS + (220,)), W / 2, 1360, alpha=a * clamp((lt - 0.8) / 0.2))


def scene_skill(f, lt, n):
    key, name, desc, tag, vis = SKILLS[n]
    a = clamp(lt / 0.15) * clamp((SCENE - lt) / 0.22)
    badge = j_keep(('b', n), lambda: pill(f'{n + 1:02d}/{len(SKILLS)}', 'bodyx', 36, WHITE, CRIMSON + (255,)))
    tagp = j_keep(('t', n), lambda: pill(tag, 'bodyb', 28, WHITE, GLASS + (220,)))
    paste(f, badge, 70 - (1 - out3(lt / 0.3)) * 60, 250, a)
    paste(f, tagp, 70 + badge.width + 16, 250 + (badge.height - tagp.height) / 2, a * clamp((lt - 0.1) / 0.2))
    title = j_keep(('n', n), lambda: text_block(wrap(name, 'head', 76, 940), 'head', 76, WHITE))
    paste(f, title, 66, 350 + (1 - out3((lt - 0.05) / 0.35)) * 40, a)
    body = j_keep(('d', n), lambda: text_block(wrap(desc, 'body', 38, 920), 'body', 38, (210, 210, 214)))
    paste(f, body, 70, 360 + title.height + 10 + (1 - out3((lt - 0.15) / 0.35)) * 30, a * clamp((lt - 0.15) / 0.2))
    tmp = Frame(); tmp.W, tmp.H, tmp.img, tmp.m = W, H, f.img.copy(), np.zeros((H, W), np.float32); tmp.fx = tmp.fy = tmp.fw = 1
    VIS[vis](tmp, max(0.0, lt - 0.2))
    f.img = f.img + (tmp.img - f.img) * a


def scene_outro(f, lt):
    a = clamp(lt / 0.2) * clamp((OUTRO - lt) / 0.4)
    paste(f, label('STILL TO DO', 70, 'head9', WHITE), 70, 300, a)
    for n, item in enumerate(TODO):
        t0 = 0.3 + 0.2 * n
        if lt < t0: continue
        p = glass_panel(940, 120, 60); d = ImageDraw.Draw(p)
        d.ellipse([28, 30, 88, 90], outline=(255, 255, 255, 140), width=4)
        d.text((112, 60), item, font=font('bodyx', 40), fill=(255, 255, 255, 255), anchor='lm')
        paste_center(f, with_shadow(p, 14, 8, 0.5), W / 2 - (1 - out3((lt - t0) / 0.35)) * 80, 520 + n * 150, alpha=a * clamp((lt - t0) / 0.12))
    if lt > 1.4:
        paste_center(f, logo(84), W / 2, 1260, lerp(0.6, 1, overshoot((lt - 1.4) / 0.35)), 0, a * clamp((lt - 1.4) / 0.2))
        paste_center(f, label('Send your first clip', 44, 'bodyb', (220, 220, 224)), W / 2, 1360, alpha=a * clamp((lt - 1.6) / 0.2))


def render_at(t):
    f = Frame(); f.W, f.H, f.img, f.m = W, H, background(t), np.zeros((H, W), np.float32); f.fx = f.fy = f.fw = 1
    if t < INTRO: scene_intro(f, t)
    elif t < INTRO + SCENE * len(SKILLS):
        n = int((t - INTRO) // SCENE); scene_skill(f, (t - INTRO) - n * SCENE, n)
    else: scene_outro(f, t - INTRO - SCENE * len(SKILLS))
    return (np.clip(f.img, 0, 1) * 255 + 0.5).astype(np.uint8)


def main(dst):
    total = INTRO + SCENE * len(SKILLS) + OUTRO
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-stream_loop', '-1', '-i', MUSIC, '-filter_complex', f'[1:a]atrim=0:{total},afade=t=in:d=0.6,afade=t=out:st={total - 2}:d=2,loudnorm=I=-16:TP=-1.5[a]',
                            '-map', '0:v', '-map', '[a]', '-t', f'{total}', '-c:v', 'libx264', '-crf', '18', '-preset', 'medium', '-pix_fmt', 'yuv420p',
                            '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', dst], stdin=subprocess.PIPE)
    for i in range(int(total * FPS)):
        t = i / FPS
        enc.stdin.write(render_at(t).tobytes())
        if i % 150 == 0: print(f'{t:5.1f}/{total:.1f}s', flush=True)
    enc.stdin.close(); enc.wait(); print('Done:', dst)


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == '--still':
        for t in sys.argv[3].split(','):
            Image.fromarray(render_at(float(t))).save(os.path.join(sys.argv[2], f'still_{float(t):05.1f}.png'))
        sys.exit()
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, 'exports', 'onealpha-skills-showcase.mp4'))
