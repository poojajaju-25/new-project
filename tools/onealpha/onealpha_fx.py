#!/usr/bin/env python3
"""OneAlpha effects: the effects skill's fx.py, rebranded, plus extra effects.

Run it with the effects skill's own Python (it has mediapipe and opencv):
    $FX/.venv/bin/python tools/onealpha/onealpha_fx.py --plan plan.json in.mp4 out.mp4
    $FX/.venv/bin/python tools/onealpha/onealpha_fx.py --list

It loads fx.py from the installed effects skill (or $FX_PY), swaps the
skill's demo branding for OneAlpha's (crimson accent, @onealphaventures),
then registers these extra effects:

  paper-cut      you become a paper cut-out sticker on a craft-paper wall
  vertigo        dolly zoom: the room rushes in while you stay the same size
  frame-break    the shot becomes a framed window and you break out of it
  green-screen   keys out the background (green or not) with a wipe to a new place
  chroma-bg      the same key, no wipe (to keep the new place after green-screen)
  glass-type     a giant frosted-glass word behind you
  zoom-through   punch through to a b-roll shot and out again
  pull-back      the camera pulls back to reveal you on the big screen
  doodle-boil    marker doodles around you that wobble like hand-drawn animation
  oa-label       a small "01/17  NAME" pill (for demo reels)
  oa-logo        the OneAlpha logo in the top-right safe zone
"""
import glob, math, os, random, sys, types

import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter

CRIMSON = (181, 25, 29)
SLATE = (102, 102, 102)
GLASS = (20, 23, 26)
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))


def _find_fx():
    if os.environ.get('FX_PY'): return os.environ['FX_PY']
    pats = [os.path.expanduser('~/.claude/plugins/**/effects/skills/effects/scripts/fx.py'),
            os.path.expanduser('~/.claude/skills/effects/scripts/fx.py')]
    for p in pats:
        hits = glob.glob(p, recursive=True)
        if hits: return hits[0]
    sys.exit('Could not find the effects skill (fx.py). Set FX_PY=/path/to/fx.py')


FX_PATH = _find_fx()
_src = open(FX_PATH, encoding='utf-8').read()
for a, b in [('@vibha.in.progress', '@onealphaventures'), ('vibha.in.progress', 'onealphaventures'),
             ('(217, 119, 87', '(181, 25, 29'), ("'Edited by |Claude'", "'Edited by |OneAlpha'"),
             ("pre, hi = 'Edited by ', 'Claude'", "pre, hi = 'Edited by ', 'OneAlpha'")]:
    _src = _src.replace(a, b)
_src = _src.replace("if __name__ == '__main__':\n    main()", '')
fx = types.ModuleType('fx'); fx.__file__ = FX_PATH
exec(compile(_src, FX_PATH, 'exec'), fx.__dict__)
sys.modules['fx'] = fx

effect, clamp, ease_out, ease_back, ease_inout = fx.effect, fx.clamp, fx.ease_out, fx.ease_back, fx.ease_inout
comp, place, camera, text_img, rrect, shadowed, to_np, cached, font = fx.comp, fx.place, fx.camera, fx.text_img, fx.rrect, fx.shadowed, fx.to_np, fx.cached, fx.font


def fade(c, e, t=0.2): return clamp((e.d - c.lt) / t)


def load_bg(e, c, key='bg', default=None, focus_x=0.5):
    """An image (or a frame of a video) from option `key`, cropped to fill the frame."""
    def mk():
        p = e.o.get(key, default)
        if p and p.lower().endswith(('.mp4', '.mov', '.webm')):
            cap = cv2.VideoCapture(p); cap.set(cv2.CAP_PROP_POS_MSEC, float(e.o.get('bg_at', 1.0)) * 1000)
            ok, fr = cap.read(); cap.release(); im = cv2.cvtColor(fr, cv2.COLOR_BGR2RGB) if ok else None
        elif p and os.path.exists(p):
            im = np.asarray(Image.open(p).convert('RGB'))
        else:
            im = None
        if im is None:  # a brand gradient if no picture was given
            yy = np.linspace(0, 1, c.H, dtype=np.float32)[:, None, None]
            return np.ones((c.H, c.W, 3), np.float32) * (np.float32([25, 25, 25]) / 255 * (1 - yy) + np.float32(CRIMSON) / 255 * 0.55 * yy)
        h, w = im.shape[:2]; s = max(c.W / w, c.H / h)
        im = cv2.resize(im, (int(w * s + 1), int(h * s + 1)), interpolation=cv2.INTER_AREA)
        fxp = float(e.o.get('focus_x', focus_x))
        x0 = int(clamp(im.shape[1] * fxp - c.W / 2, 0, im.shape[1] - c.W)); y0 = (im.shape[0] - c.H) // 2
        return im[y0:y0 + c.H, x0:x0 + c.W].astype(np.float32) / 255
    return cached(e, 'bg_' + key, mk)


def zoom_img(img, z, cx, cy):
    """Scale an image by z about (cx, cy), keeping the frame size (z < 1 reflects the edges)."""
    H, W = img.shape[:2]
    M = np.float32([[z, 0, cx - z * cx], [0, z, cy - z * cy]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def radial_blur(img, cx, cy, amt, n=6):
    if amt <= 0.002: return img
    acc = img.copy()
    for k in range(1, n): acc += zoom_img(img, 1 + amt * k / n, cx, cy)
    return acc / n


def person_rgba(c, grow=0):
    m = c.m
    if grow: m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1, 2 * grow + 1)))
    return m


def key_alpha(c):
    """Foreground alpha: the person mask, widened by a chroma key when the wall is green."""
    img = c.img; r, g, b = img[..., 0], img[..., 1], img[..., 2]
    greenness = np.clip((g - np.maximum(r, b)) * 4.0, 0, 1)
    fg_key = 1 - cv2.GaussianBlur(greenness, (0, 0), 1.5)
    if float(greenness.mean()) > 0.15:  # a real green screen: trust the key, keep the mask for the edges
        a = np.clip(fg_key * 1.15 - 0.1, 0, 1)
        # despill: pull green down to the other channels where it dominates
        lim = np.maximum(r, b); img[..., 1] = np.where(g > lim, lim + (g - lim) * 0.25, g)
    else:
        a = c.m
    return a


# ---------- labels and logo ----------
@effect('oa-label', 'a small "01/17  NAME" pill at the top of the frame')
def fx_oa_label(c, e):
    u = c.W / 1080; al = fade(c, e, 0.15) * clamp(c.lt / 0.12)
    num, name = (e.o.get('text', '01/17|EFFECT').split('|') + [''])[:2]
    a = text_img(num, 40 * u, 'montb', CRIMSON); b = text_img(name.upper(), 40 * u, 'montb', (255, 255, 255))
    pw, ph = int(a.width + b.width + 10 * u), int(max(a.height, b.height) + 6 * u)
    pill = rrect(pw, ph, ph / 2, GLASS + (215,), outline=(255, 255, 255, 40), width=max(2, int(2 * u)))
    pill.alpha_composite(a, (int(8 * u), (ph - a.height) // 2)); pill.alpha_composite(b, (int(a.width + 2 * u), (ph - b.height) // 2))
    x = 70 * u + (1 - ease_out(c.lt / 0.3)) * -40 * u
    comp(c, shadowed(pill, 12, 6, 110), x - 24, c.H - 330 * u - 24, al)  # bottom: keeps the top free for titles


@effect('oa-logo', 'the OneAlpha logo in the top-right safe zone')
def fx_oa_logo(c, e):
    u = c.W / 1080
    def mk():
        here = os.path.join(os.path.dirname(HERE), 'brand', 'onealpha-logo.png')  # inside the skill
        p = e.o.get('logo', here if os.path.exists(here) else os.path.join(REPO, 'public', 'brand', 'onealpha-logo.png'))
        im = Image.open(p).convert('RGBA'); h = int(56 * u)
        return im.resize((int(im.width * h / im.height), h), Image.LANCZOS)
    lg = cached(e, 'logo', mk)
    comp(c, lg, c.W - 70 * u - lg.width, 232 * u + 4 * u, 0.92 * clamp(c.lt / 0.3))


# ---------- the extra effects ----------
def torn_strip(w, h, color, seed=3, jag=0.06):
    rnd = random.Random(seed); im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    top = [(x, h * jag + rnd.uniform(-1, 1) * h * jag) for x in range(0, w + 18, 18)]
    bot = [(x, h * (1 - jag) + rnd.uniform(-1, 1) * h * jag) for x in range(w + 18, -18, -18)]
    d.polygon(top + bot, fill=color + (255,))
    return im


@effect('paper-cut', 'you become a paper cut-out sticker on a craft-paper wall')
def fx_paper_cut(c, e):
    W, H = c.W, c.H; u = W / 1080; k = ease_out(c.lt / 0.25) * fade(c, e)
    def paper():
        rng = np.random.default_rng(7)
        n = cv2.GaussianBlur(rng.normal(0, 1, (H // 4, W // 4)).astype(np.float32), (0, 0), 1.2)
        n = cv2.resize(n, (W, H)) * 0.025
        base = np.ones((H, W, 3), np.float32) * (np.float32(fx.CREAM) / 255)
        return np.clip(base + n[..., None], 0, 1)
    bg = cached(e, 'paper', paper).copy()
    words = e.o.get('text', 'BUILT|TO SCALE').split('|')
    strip_y = [0.16, 0.30]
    for i, wd in enumerate(words[:2]):
        col = CRIMSON if i == 0 else fx.INK
        def mk(i=i, wd=wd, col=col):
            t = fx.fit_text(wd, W * 0.82, 'anton', 330 * u, fill=(255, 255, 255))
            s = torn_strip(int(W * 1.1), int(t.height * 0.92), col, seed=11 + i)
            s.alpha_composite(t, ((s.width - t.width) // 2, (s.height - t.height) // 2))
            return shadowed(s, 10, 6, 90)
        strip = cached(e, f'strip{i}', mk)
        kk = ease_back((c.lt - 0.08 * i) / 0.3)
        tmp = fx.Ctx(); tmp.W, tmp.H, tmp.img, tmp.m = W, H, bg, np.zeros((H, W), np.float32)
        place(tmp, strip, W / 2 + (1 - kk) * W * (1 if i else -1), H * strip_y[i], 1, (-3, 2.5)[i], 1)
        bg = tmp.img
    # the person: stop-motion wobble (12 fps), white sticker border and a drop shadow
    step = math.floor(c.lt * 12); rnd = random.Random(step)
    ang = rnd.uniform(-1.6, 1.6) * k; dx, dy = rnd.uniform(-4, 4) * u * k, rnd.uniform(-4, 4) * u * k
    M = cv2.getRotationMatrix2D((c.fx, c.fy + c.fw * 2), ang, 1.0); M[0, 2] += dx; M[1, 2] += dy
    img = cv2.warpAffine(c.img, M, (W, H), borderMode=cv2.BORDER_REFLECT)
    m = cv2.warpAffine(c.m, M, (W, H))
    m = np.clip((cv2.GaussianBlur(m, (0, 0), 1.5) - 0.5) * 3 + 0.5, 0, 1)
    border = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(26 * u) | 1,) * 2))
    border = np.clip(cv2.GaussianBlur(border, (0, 0), 1.2) * 1.4, 0, 1)
    sh = cv2.GaussianBlur(np.roll(np.roll(border, int(14 * u), 0), int(10 * u), 1), (0, 0), 10 * u) * 0.45
    q = np.round(img * 10) / 10  # slightly posterised, like printed paper
    img = img * 0.6 + q * 0.4
    out = bg * (1 - sh[..., None])
    out = out * (1 - border[..., None]) + border[..., None]
    out = out * (1 - m[..., None]) + img * m[..., None]
    c.img = c.img * (1 - k) + out * k
    c.m = m


@effect('vertigo', 'dolly zoom: the room rushes in while you stay the same size')
def fx_vertigo(c, e):
    W, H = c.W, c.H; s = 4
    small = cv2.resize(c.img, (W // s, H // s), interpolation=cv2.INTER_AREA)
    ms = cv2.resize(c.m, (W // s, H // s)); hole = (cv2.dilate((ms > 0.25).astype(np.uint8), np.ones((9, 9), np.uint8)) * 255)
    fill = cv2.inpaint((small * 255).astype(np.uint8), hole, 6, cv2.INPAINT_TELEA).astype(np.float32) / 255
    fill = cv2.GaussianBlur(fill, (0, 0), 2)
    bg = cv2.resize(fill, (W, H), interpolation=cv2.INTER_CUBIC)
    sharp = c.img * (1 - cv2.resize(hole, (W, H))[..., None].astype(np.float32) / 255)
    hm = cv2.resize(hole, (W, H)).astype(np.float32)[..., None] / 255
    bg = sharp + bg * hm
    p = ease_inout(c.lt / max(0.3, e.d - 0.15)); zmax = float(e.o.get('zoom', 1.55))
    z = 1 + (zmax - 1) * p
    back = zoom_img(bg, z, c.fx, c.fy + c.fw * 0.6)
    back = radial_blur(back, c.fx, c.fy, 0.025 * math.sin(math.pi * p))
    a = np.clip((cv2.GaussianBlur(c.m, (0, 0), 1.2) - 0.5) * 2.2 + 0.5, 0, 1)[..., None]
    c.img = back * (1 - a) + c.img * a
    fx.vignette(c, 0.35 * math.sin(math.pi * clamp(c.lt / e.d)))


@effect('frame-break', 'the shot becomes a framed window and you break out of it')
def fx_frame_break(c, e):
    W, H = c.W, c.H; u = W / 1080; k = ease_back(c.lt / 0.35); al = clamp(c.lt / 0.15) * fade(c, e)
    def mkbg():
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        g = np.exp(-(((xx - W * 0.5) / (W * 0.7)) ** 2 + ((yy - H * 0.55) / (H * 0.45)) ** 2))[..., None]
        bg = np.float32([25, 25, 25]) / 255 * (1 - g * 0.6) + np.float32(CRIMSON) / 255 * g * 0.6
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for j, wd in enumerate(e.o.get('text', 'BREAK|THE|FRAME').split('|')):
            f = font('anton', 300 * u); d.text((W / 2, H * (0.12 + 0.2 * j)), wd, font=f, anchor='mt', fill=(255, 255, 255, 0), stroke_width=int(3 * u), stroke_fill=(255, 255, 255, 70))
        L = to_np(lay); return bg * (1 - L[..., 3:4]) + L[..., :3] * L[..., 3:4]
    bg = cached(e, 'bg', mkbg)
    x0, x1 = W * 0.1, W * 0.9
    y0 = clamp(c.fy + c.fw * 0.75, H * 0.25, H * 0.6); y1 = min(H * 0.86, y0 + (x1 - x0) * 1.15)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; hw, hh = (x1 - x0) / 2 * k, (y1 - y0) / 2 * k
    win = np.zeros((H, W), np.float32)
    if hw > 2 and hh > 2:
        cv2.rectangle(win, (int(cx - hw), int(cy - hh)), (int(cx + hw), int(cy + hh)), 1.0, -1)
    bw = int(16 * u)
    border = np.zeros((H, W), np.float32)
    if hw > 2 and hh > 2:
        cv2.rectangle(border, (int(cx - hw), int(cy - hh)), (int(cx + hw), int(cy + hh)), 1.0, bw)
    sh = cv2.GaussianBlur(np.roll(win + border, int(20 * u), 0), (0, 0), 24 * u) * 0.6
    out = bg * (1 - sh[..., None])
    out = out * (1 - win[..., None]) + c.img * win[..., None]
    out = out * (1 - border[..., None]) + border[..., None]
    a = np.clip((cv2.GaussianBlur(c.m, (0, 0), 1.2) - 0.5) * 2.4 + 0.5, 0, 1)
    a = a * (1 - win)  # outside the window: the part of you that breaks out
    out = out * (1 - a[..., None]) + c.img * a[..., None]
    c.img = c.img * (1 - al) + out * al


@effect('chroma-bg', 'key out the background and put you somewhere else')
def fx_chroma_bg(c, e):
    bg = load_bg(e, c, 'bg')
    a = key_alpha(c)[..., None]
    c.img = bg * (1 - a) + c.img * a; c.m = a[..., 0]


@effect('green-screen', 'keys out the background with a diagonal wipe to a new place')
def fx_green_screen(c, e):
    W, H = c.W, c.H; u = W / 1080
    bg = load_bg(e, c, 'bg')
    bgz = zoom_img(bg, 1.12 - 0.08 * ease_out(c.lt / e.d), W / 2, H / 2)
    a = key_alpha(c)
    p = ease_inout((c.lt - 0.25) / 0.6)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    edge = (xx / W * 0.5 + (1 - yy / H) * 0.5)  # bottom-left to top-right
    reveal = np.clip((p * 1.3 - edge) / 0.04, 0, 1)
    keyed = bgz * (1 - a[..., None]) + c.img * a[..., None]
    out = c.img * (1 - reveal[..., None]) + keyed * reveal[..., None]
    line = np.exp(-((p * 1.3 - edge - 0.02) / 0.008) ** 2) * (p > 0) * (p < 1)
    out = out * (1 - line[..., None] * 0.9) + np.float32(CRIMSON)[None, None] / 255 * line[..., None] * 0.9
    c.img = out; c.m = a


@effect('glass-type', 'a giant frosted-glass word behind you')
def fx_glass_type(c, e):
    W, H = c.W, c.H; u = W / 1080; al = fade(c, e)
    word = e.o.get('text', 'SCALE')
    def mk():
        t = fx.fit_text(word, W * 0.94, 'anton', 520 * u, fill=(255, 255, 255))
        return to_np(t)[..., 3]
    tm = cached(e, 'tm', mk); th, tw = tm.shape
    k = ease_out(c.lt / 0.45)
    cy = clamp(c.fy - c.fw * 0.1, H * 0.2, H * 0.4) + (1 - k) * 60 * u
    x0, y0 = int((W - tw) / 2), int(cy - th / 2)
    full = np.zeros((H, W), np.float32)
    ys, xs = max(0, y0), max(0, x0); ye, xe = min(H, y0 + th), min(W, x0 + tw)
    full[ys:ye, xs:xe] = tm[ys - y0:ye - y0, xs - x0:xe - x0]
    blur = cv2.GaussianBlur(c.img, (0, 0), 22 * u)
    off = int(18 * u * (1 - 0.3 * math.sin(c.lt * 3)))
    refr = np.roll(np.roll(blur, off, 1), -off // 2, 0)
    glassc = np.clip(refr * 0.55 + 0.38 + np.float32(CRIMSON)[None, None] / 255 * 0.10, 0, 1)
    inner = cv2.erode(full, np.ones((int(7 * u) | 1,) * 2, np.uint8)); rim = np.clip(full - inner, 0, 1)
    hi = np.clip(full - np.roll(np.roll(inner, int(6 * u), 0), int(6 * u), 1), 0, 1)
    sh = cv2.GaussianBlur(np.roll(full, int(16 * u), 0), (0, 0), 18 * u) * 0.4
    a = (1 - c.m) * al * k
    out = c.img * (1 - (sh * a)[..., None])
    fa = (full * a)[..., None]
    out = out * (1 - fa) + glassc * fa
    out = out + (rim * 0.35 + hi * 0.55)[..., None] * a[..., None]
    c.img = np.clip(out, 0, 1)


@effect('zoom-through', 'punch through to a b-roll shot and back out')
def fx_zoom_through(c, e):
    W, H = c.W, c.H; p = c.lt / e.d
    bg = load_bg(e, c, 'bg')
    if p < 0.32:
        q = ease_inout(p / 0.32) ** 1.6; z = 1 + 1.0 * q
        img = zoom_img(c.img, z, c.fx, c.fy); c.img = radial_blur(img, c.fx, c.fy, 0.12 * q, 7)
        c.img = c.img + (q ** 6) * 0.6
    elif p < 0.8:
        q = ease_out((p - 0.32) / 0.3); z = 2.0 - 1.0 * q
        img = zoom_img(bg, z * (1 + 0.05 * (p - 0.32)), W / 2, H * 0.45)
        c.img = radial_blur(img, W / 2, H * 0.45, 0.12 * (1 - q), 7) + max(0, 1 - q * 4) * 0.6
        c.m = np.zeros_like(c.m)
    else:
        q = ease_out((p - 0.8) / 0.2); z = 1.6 - 0.6 * q
        img = zoom_img(c.img, z, c.fx, c.fy); c.img = radial_blur(img, c.fx, c.fy, 0.08 * (1 - q), 6)
    c.img = np.clip(c.img, 0, 1)


@effect('pull-back', 'the camera pulls back to reveal you on the big screen')
def fx_pull_back(c, e):
    W, H = c.W, c.H; u = W / 1080; p = c.lt
    if p < 0.5:
        q = ease_out(p / 0.5); fx.face_cam(c, 1.8 - 0.8 * q); return
    q = ease_inout((p - 0.5) / 0.8); s = 1 - 0.56 * q
    bg = load_bg(e, c, 'bg', focus_x=float(e.o.get('focus_x', 0.33)))
    cx, cy = W / 2, H * 0.5 - (H * 0.5 - H * float(e.o.get('screen_y', 0.27))) * q
    iw, ih = int(W * s), int(H * s)
    inset = cv2.resize(c.img, (iw, ih), interpolation=cv2.INTER_AREA)
    out = bg.copy() * (0.55 + 0.45 * (1 - q)) if q < 1 else bg * 0.55
    gl = np.zeros((H, W), np.float32); x0, y0 = int(cx - iw / 2), int(cy - ih / 2)
    cv2.rectangle(gl, (x0, y0), (x0 + iw, y0 + ih), 1.0, -1)
    glow = cv2.GaussianBlur(gl, (0, 0), 60 * u)[..., None]
    out = out + glow * (np.float32([255, 220, 200]) / 255) * 0.35 * q
    xs, ys = max(0, x0), max(0, y0); xe, ye = min(W, x0 + iw), min(H, y0 + ih)
    out[ys:ye, xs:xe] = inset[ys - y0:ye - y0, xs - x0:xe - x0]
    if q > 0.01:
        cv2.rectangle(out, (x0, y0), (x0 + iw, y0 + ih), (0.08, 0.08, 0.09), max(2, int(10 * u * q)))
    mm = np.zeros_like(c.m); mm[ys:ye, xs:xe] = cv2.resize(c.m, (iw, ih))[ys - y0:ye - y0, xs - x0:xe - x0]
    c.img = np.clip(out, 0, 1); c.m = mm
    c.fx, c.fy, c.fw = x0 + c.fx * s, y0 + c.fy * s, c.fw * s
    if q > 0.6:
        lab = text_img(e.o.get('text', 'LIVE ON STAGE'), 44 * u, 'montb', (255, 255, 255))
        pill = rrect(lab.width + 30 * u, lab.height + 6 * u, (lab.height + 6 * u) / 2, CRIMSON + (240,))
        pill.alpha_composite(lab, (int(15 * u), int(3 * u)))
        place(c, shadowed(pill, 10, 5, 120), cx, y0 + ih + 70 * u, 0.6 + 0.4 * ease_back((q - 0.6) / 0.4), 0, clamp((q - 0.6) / 0.1))


@effect('doodle-boil', 'marker doodles around you that wobble like hand-drawn animation')
def fx_doodle_boil(c, e):
    step = math.floor(c.lt * 8); rnd = random.Random(step * 13 + 5)
    ox, oy, ow = c.fx, c.fy, c.fw
    c.fx += rnd.uniform(-1, 1) * ow * 0.035; c.fy += rnd.uniform(-1, 1) * ow * 0.035; c.fw *= 1 + rnd.uniform(-0.03, 0.03)
    fx.EFFECTS['scribble'][0](c, e)
    c.fx, c.fy, c.fw = ox, oy, ow


# ---------- close-up safe versions (OneAlpha style) ----------
def make_room(c, k, target=0.34, face_y=0.30, fade_bottom=0):
    """Pull a tight close-up back so the face is `target` of the frame width, centred at `face_y`
    of the height. The space around it is filled with a soft, dark, blurred copy of the shot.
    k (0..1) animates it. Does nothing if the face is already small enough."""
    W, H = c.W, c.H
    s_t = min(1.0, target * W / max(c.fw, 1.0))
    if s_t > 0.97 or k <= 0: return (0, 0, W, H)
    s = 1 + (s_t - 1) * k
    tx = (W / 2 - s * c.fx) * k + 0 * (1 - k); ty = (face_y * H - s * c.fy) * k
    M = np.float32([[s, 0, tx], [0, s, ty]])
    shot = cv2.warpAffine(c.img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    x0, y0 = max(0, int(tx)), max(0, int(ty)); x1, y1 = min(W, int(tx + s * W)), min(H, int(ty + s * H))
    r = int(56 * (W / 1080) * k)
    card = Image.new('L', (W, H), 0); ImageDraw.Draw(card).rounded_rectangle([x0, y0, x1 - 1, y1 - 1], r, fill=255)
    rect = cv2.GaussianBlur(np.asarray(card, np.float32) / 255, (0, 0), 1.2)
    if fade_bottom:
        yy = np.arange(H, dtype=np.float32)[:, None]
        rect = rect * np.clip((y1 - yy) / fade_bottom, 0, 1) ** 1.5
    small = cv2.resize(c.img, (W // 10, H // 10), interpolation=cv2.INTER_AREA)
    fill = cv2.resize(cv2.GaussianBlur(small, (0, 0), 4), (W, H), interpolation=cv2.INTER_LINEAR)
    fill = fill * 0.40 + np.float32(GLASS)[None, None] / 255 * 0.35
    sh = cv2.GaussianBlur(np.roll(rect, int(24 * W / 1080), 0), (0, 0), 30 * W / 1080) * 0.55 * k
    fill = fill * (1 - sh[..., None])
    c.img = fill * (1 - rect[..., None]) + shot * rect[..., None]
    c.m = cv2.warpAffine(c.m, M, (W, H)) * rect
    c.fx, c.fy, c.fw = s * c.fx + tx, s * c.fy + ty, s * c.fw
    return (x0, y0, x1, y1)


def room_k(c, e, t_in=0.35, t_out=0.25):
    return ease_inout(c.lt / t_in) * ease_inout((e.d - c.lt) / t_out)


def frosted_pill(c, blurred, x, y, w, h, fill=GLASS, alpha=0.8, r=None):
    """A dark frosted-glass pill: the blurred shot behind it, tinted rgba(20, 23, 26, 0.8)."""
    W, H = c.W, c.H; x, y, w, h = int(x), int(y), int(w), int(h); r = h / 2 if r is None else r
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0: return None
    back = np.zeros((h, w, 3), np.float32); back[y0 - y:y1 - y, x0 - x:x1 - x] = blurred[y0:y1, x0:x1]
    body = back * (1 - alpha) + np.float32(fill)[None, None] / 255 * alpha
    im = Image.fromarray((np.clip(body, 0, 1) * 255).astype(np.uint8)).convert('RGBA')
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], int(r), fill=255); im.putalpha(m)
    ImageDraw.Draw(im).rounded_rectangle([1, 1, w - 2, h - 2], int(r), outline=(255, 255, 255, 36), width=2)
    return im


@effect('oa-checklist', 'OneAlpha checklist: frosted pills pop in one by one, each ticks with a crimson check')
def fx_oa_checklist(c, e):
    W, H = c.W, c.H; u = W / 1080; al = fade(c, e)
    make_room(c, room_k(c, e), float(e.o.get('room', 0.46)), 0.26)
    items = [x.split('::')[0] for x in e.o.get('text', 'Grade-A sheds|Near Chennai port|Built-to-suit|Solar rooftops').split('|')]
    title = e.o.get('title', '')
    n = len(items); bottom = H - 400 * u
    chin = c.fy + c.fw * 0.85
    rows = n + (1 if title else 0); gap = 18 * u
    rh = clamp((bottom - chin - 30 * u) / rows - gap, 70 * u, 112 * u)
    y = bottom - rows * (rh + gap)
    small = cv2.resize(c.img, (W // 6, H // 6), interpolation=cv2.INTER_AREA)
    blurred = cv2.resize(cv2.GaussianBlur(small, (0, 0), 3), (W, H), interpolation=cv2.INTER_LINEAR)
    fs = rh * 0.40; x0 = 70 * u
    if title:
        kt = ease_back(c.lt / 0.3)
        t = text_img(title.upper(), fs * 0.9, 'montb', (255, 255, 255))
        pw, ph = t.width + 40 * u, rh * 0.8
        pill = rrect(pw, ph, ph / 2, CRIMSON + (255,)); pill.alpha_composite(t, (int(20 * u), int((ph - t.height) / 2)))
        place(c, shadowed(pill, 12, 6, 110), x0 + pw / 2 - (1 - kt) * 40 * u, y + ph / 2, 0.85 + 0.15 * kt, 0, al * clamp(c.lt / 0.1))
        y += rh + gap
    span = max(0.6, e.d - 0.7)
    for i, txt in enumerate(items):
        t0 = 0.3 + span * i / n
        if c.lt < t0: break
        k = ease_back((c.lt - t0) / 0.3); kc = ease_out((c.lt - t0 - 0.2) / 0.3)
        tim = text_img(txt, fs, 'uib', (255, 255, 255))
        pw = int(rh * 1.05 + tim.width + 30 * u); ph = int(rh)
        px = x0 - (1 - k) * 80 * u
        pill = frosted_pill(c, blurred, px, y, pw, ph)
        if pill is not None:
            d = ImageDraw.Draw(pill); cr = ph * 0.32; cx_, cy_ = ph * 0.52, ph / 2
            q = ease_back(kc) if kc > 0 else 0
            if q > 0:
                rr = cr * (0.5 + 0.5 * q)
                d.ellipse([cx_ - rr, cy_ - rr, cx_ + rr, cy_ + rr], fill=CRIMSON + (255,))
                pts = [(cx_ - rr * 0.45, cy_ + rr * 0.02), (cx_ - rr * 0.1, cy_ + rr * 0.38), (cx_ + rr * 0.5, cy_ - rr * 0.35)]
                L1 = math.dist(pts[0], pts[1]); L2 = math.dist(pts[1], pts[2]); lw = int(max(3, rr * 0.22))
                drawn = clamp((c.lt - t0 - 0.3) / 0.2) * (L1 + L2)
                if drawn > 0:
                    a = min(1, drawn / L1); d.line([pts[0], (pts[0][0] + (pts[1][0] - pts[0][0]) * a, pts[0][1] + (pts[1][1] - pts[0][1]) * a)], fill=(255, 255, 255, 255), width=lw)
                    if drawn > L1:
                        b = min(1, (drawn - L1) / L2); d.line([pts[1], (pts[1][0] + (pts[2][0] - pts[1][0]) * b, pts[1][1] + (pts[2][1] - pts[1][1]) * b)], fill=(255, 255, 255, 255), width=lw, joint='curve')
            else:
                d.ellipse([cx_ - cr, cy_ - cr, cx_ + cr, cy_ + cr], outline=(255, 255, 255, 110), width=max(2, int(3 * u)))
            pill.alpha_composite(tim, (int(ph * 1.0), int((ph - tim.height) / 2)))
            comp(c, shadowed(pill, 14, 8, 120), px - 28, y - 28 + 8 * u * (1 - k), al * clamp((c.lt - t0) / 0.1))
        y += rh + gap


@effect('oa-cover', 'OneAlpha magazine cover: masthead behind your head, cover lines beside you, works on close-ups')
def fx_oa_cover(c, e):
    W, H = c.W, c.H; u = W / 1080; k = ease_out(c.lt / 0.35); al = fade(c, e)
    make_room(c, room_k(c, e), float(e.o.get('room', 0.38)), 0.45)
    c.img = c.img * (1 - 0.4 * k) + fx.grade(c.img, 'pop') * 0.4 * k
    col = fx.rgb(e.o.get('color'), CRIMSON)
    title = e.o.get('text', 'ONEALPHA').upper()
    mast = cached(e, 'm', lambda: fx.fit_text(title, W * 0.9, 'anton', 600 * u, fill=col))
    head_top = c.fy - c.fw * 0.95
    mh = mast.height; my = clamp(head_top + mh * 0.18 - mh / 2, 250 * u + mh / 2, H * 0.4)  # head overlaps only the bottom of the title
    place(c, mast, W / 2, my - (1 - k) * 60 * u, 1, 0, al * k, behind=True)
    iss = cached(e, 'i', lambda: text_img(e.o.get('issue', 'THE GROWTH ISSUE  ·  2026'), 30 * u, 'mono', (255, 255, 255), shadow=3))
    place(c, iss, W / 2, my - mh / 2 + 10 * u, 1, 0, al * k, behind=True)
    lines = e.o.get('lines', "Chennai's|next industrial|address").split('|')
    y = max(c.fy + c.fw * 0.9, H * 0.50); maxw = W * 0.40
    for j, ln in enumerate(lines):
        big = j == 0
        im = cached(e, ('l', j), lambda: fx.fit_text(ln, maxw, 'serif' if big else 'montb', (96 if big else 54) * u,
                                                  fill=(255, 255, 255) if big else (255, 255, 255), shadow=8))
        kj = ease_out((c.lt - 0.2 - 0.1 * j) / 0.3)
        comp(c, im, 60 * u - (1 - kj) * 60 * u, y, al * kj); y += im.height * 0.82
    def barcode():  # an issue-number barcode: bar widths come from the digits
        digits = str(e.o.get('barcode', '8901234567012')); bw, bh = int(W * 0.17), int(W * 0.095)
        im = Image.new('RGBA', (bw, bh), (255, 255, 255, 255)); d = ImageDraw.Draw(im)
        bars = [1 + int(ch) % 4 for ch in digits * 4]; x, unit = 10, max(1, (bw - 20) // (sum(bars) * 2))
        for j, b in enumerate(bars):
            if j % 2 == 0: d.rectangle([x, 6, x + b * unit - 1, bh - 22], fill=(0, 0, 0, 255))
            x += b * unit + unit
            if x > bw - 10: break
        d.text((bw / 2, bh - 4), digits, font=font('mono', bh * 0.16), fill=(0, 0, 0, 255), anchor='mb')
        return im
    bc = cached(e, 'b', barcode)
    comp(c, bc, W - 70 * u - bc.width, H - 420 * u - bc.height, al * k)


@effect('oa-couch-wall', 'OneAlpha couch wall: your reels fill the wall behind you, a counter ticks up below')
def fx_oa_couch_wall(c, e):
    W, H = c.W, c.H; u = W / 1080; al = fade(c, e)
    box = make_room(c, room_k(c, e), float(e.o.get('room', 0.40)), 0.40, fade_bottom=320 * u)
    ch_est = 230 * u; cy_counter = min(box[3] - ch_est * 0.5, H - 420 * u - ch_est)
    cols, rows = 3, 4; gap = 22 * u; tw = (W - 2 * 50 * u - (cols - 1) * gap) / cols; th = tw * 16 / 9
    top = 230 * u
    cards = e.cards or []
    for i in range(cols * rows):
        t0 = 0.12 + 0.05 * i
        if c.lt < t0 or not cards: break
        im = cached(e, ('t', i), lambda i=i: fx.card(fx.vary(cards[i % len(cards)], i), int(tw)))
        r, q = divmod(i, cols)
        cx = 50 * u + q * (tw + gap) + tw / 2; cy = top + r * (th + gap) + th / 2
        if cy - th / 2 > cy_counter: continue
        k = ease_back((c.lt - t0) / 0.3)
        place(c, im, cx, cy, 0.6 + 0.4 * k, 0, al * clamp((c.lt - t0) / 0.08), behind=True)
    # counter card: frosted, fully in front, above the bottom safe zone
    t1 = 0.35
    if c.lt > t1:
        k = ease_out((c.lt - t1) / 0.3)
        target = float(str(e.o.get('count', 1200)).replace(',', ''))
        val = target * ease_out((c.lt - t1) / max(0.4, e.d - t1 - 0.4))
        num = text_img(f"{int(val):,}", 120 * u, 'montb', (255, 255, 255))
        lab = text_img(e.o.get('label', 'site visits this month'), 38 * u, 'uib', (200, 200, 204))
        cw, ch = W - 140 * u, num.height + lab.height + 40 * u
        y = cy_counter + (ch_est - ch) / 2 + (1 - k) * 40 * u
        small = cv2.resize(c.img, (W // 6, H // 6), interpolation=cv2.INTER_AREA)
        blurred = cv2.resize(cv2.GaussianBlur(small, (0, 0), 3), (W, H), interpolation=cv2.INTER_LINEAR)
        pill = frosted_pill(c, blurred, 70 * u, y, cw, ch, r=40 * u)
        if pill is not None:
            d = ImageDraw.Draw(pill); d.rounded_rectangle([0, 0, 14 * u, ch], 7 * u, fill=CRIMSON + (255,))
            pill.alpha_composite(num, (int(40 * u), int(10 * u)))
            pill.alpha_composite(lab, (int(54 * u), int(num.height - 6 * u)))
            comp(c, shadowed(pill, 16, 8, 130), 70 * u - 32, y - 32, al * k)

fx.CARD_FX = tuple(fx.CARD_FX) + ('oa-couch-wall',)

if __name__ == '__main__':
    fx.main()
