"""OneAlpha effects. Each effect gets the frame `f` (f.img, f.m, f.fx/fy/fw, f.lt) and its job `j` (j.o options, j.d duration)."""
import math, os, random

import numpy as np
import cv2
from PIL import Image, ImageDraw

from engine import (effect, clamp, smooth, out3, overshoot, lerp, fade_out, hexrgb, label, label_fit, rounded, with_shadow,
                    paste, paste_center, zoom_to, zoom_face, scale_about, zoom_blur, punchy, darken_edges, soft_copy, frosted,
                    reel_tile, tile_tint, load_picture, as_float, font, Frame, ROOT,
                    CRIMSON, CRIMSON_LIGHT, SLATE, WHITE, GLASS, CHARCOAL, SURFACE, PAPER, INKY)

HERE = ROOT


def U(f): return f.W / 1080


def logo_path(j):
    for p in (j.o.get('logo'), os.path.join(HERE, 'brand', 'onealpha-logo.png'),
              os.path.join(HERE, '..', 'brand', 'onealpha-logo.png'),
              os.path.join(HERE, '..', '..', '..', 'public', 'brand', 'onealpha-logo.png')):
        if p and os.path.exists(p): return p
    return None


def tick_path(d, cx, cy, r, progress, color=WHITE, width=None):
    """A check mark that draws itself (progress 0..1)."""
    pts = [(cx - r * 0.45, cy + r * 0.02), (cx - r * 0.1, cy + r * 0.38), (cx + r * 0.5, cy - r * 0.35)]
    l1, l2 = math.dist(pts[0], pts[1]), math.dist(pts[1], pts[2]); s = progress * (l1 + l2); w = width or int(max(3, r * 0.22))
    if s <= 0: return
    a = min(1, s / l1); d.line([pts[0], (lerp(pts[0][0], pts[1][0], a), lerp(pts[0][1], pts[1][1], a))], fill=color + (255,), width=w)
    if s > l1:
        b = min(1, (s - l1) / l2); d.line([pts[1], (lerp(pts[1][0], pts[2][0], b), lerp(pts[1][1], pts[2][1], b))], fill=color + (255,), width=w, joint='curve')


def card_room(f, k, target=0.34, face_y=0.30, fade_bottom=0):
    """On a tight close-up, pull the shot back into a rounded card so the face is `target` of the frame width.
    The rest is a soft, dark, blurred copy of the shot. Returns the card box. Does nothing on wide shots."""
    W, H = f.W, f.H
    s_t = min(1.0, target * W / max(f.fw, 1.0))
    if s_t > 0.97 or k <= 0: return (0, 0, W, H)
    s = lerp(1, s_t, k)
    tx = (W / 2 - s * f.fx) * k; ty = (face_y * H - s * f.fy) * k
    M = np.float32([[s, 0, tx], [0, s, ty]])
    shot = cv2.warpAffine(f.img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    x0, y0 = max(0, int(tx)), max(0, int(ty)); x1, y1 = min(W, int(tx + s * W)), min(H, int(ty + s * H))
    box = Image.new('L', (W, H), 0); ImageDraw.Draw(box).rounded_rectangle([x0, y0, x1 - 1, y1 - 1], int(56 * U(f) * k), fill=255)
    a = cv2.GaussianBlur(np.asarray(box, np.float32) / 255, (0, 0), 1.2)
    if fade_bottom:
        a = a * np.clip((y1 - np.arange(H, dtype=np.float32)[:, None]) / fade_bottom, 0, 1) ** 1.5
    bg = soft_copy(f, 10, 4) * 0.40 + np.float32(GLASS) / 255 * 0.35
    sh = cv2.GaussianBlur(np.roll(a, int(24 * U(f)), 0), (0, 0), 30 * U(f)) * 0.55 * k
    bg *= (1 - sh[..., None])
    f.img = bg + (shot - bg) * a[..., None]
    f.m = cv2.warpAffine(f.m, M, (W, H)) * a
    f.fx, f.fy, f.fw = s * f.fx + tx, s * f.fy + ty, s * f.fw
    return (x0, y0, x1, y1)


def room_k(f, j, t_in=0.35, t_out=0.25): return smooth(f.lt / t_in) * smooth((j.d - f.lt) / t_out)


def person_alpha(f, sharp=2.2):
    return np.clip((cv2.GaussianBlur(f.m, (0, 0), 1.2) - 0.5) * sharp + 0.5, 0, 1)


def key_alpha(f):
    """The person: from a chroma key on a real green screen, otherwise from the person mask."""
    r, g, b = f.img[..., 0], f.img[..., 1], f.img[..., 2]
    green = np.clip((g - np.maximum(r, b)) * 4.0, 0, 1)
    if float(green.mean()) > 0.15:
        a = np.clip((1 - cv2.GaussianBlur(green, (0, 0), 1.5)) * 1.15 - 0.1, 0, 1)
        lim = np.maximum(r, b); f.img[..., 1] = np.where(g > lim, lim + (g - lim) * 0.25, g)  # remove green spill
        return a
    return f.m


# =============== brand furniture ===============
@effect('label', 'a small "01/17  NAME" pill near the bottom (for demo reels)', aliases=('oa-label',))
def fx_label(f, j):
    u = U(f); a = fade_out(f, j, 0.15) * clamp(f.lt / 0.12)
    num, name = (str(j.o.get('text', '01/17|EFFECT')).split('|') + [''])[:2]
    n = label(num, 40 * u, 'bodyx', CRIMSON); t = label(name.upper(), 40 * u, 'bodyx', WHITE)
    w, h = n.width + t.width + 10 * u, max(n.height, t.height) + 6 * u
    pill = rounded(w, h, h / 2, GLASS + (215,), outline=(255, 255, 255, 40), width=max(2, int(2 * u)))
    pill.alpha_composite(n, (int(8 * u), int((h - n.height) / 2))); pill.alpha_composite(t, (int(n.width + 2 * u), int((h - t.height) / 2)))
    paste_center(f, with_shadow(pill, 10, 5, 0.45), 70 * u + w / 2 - (1 - out3(f.lt / 0.3)) * 40 * u, f.H - 330 * u + h / 2, alpha=a)


@effect('logo', 'the OneAlpha logo in the top-right safe zone', aliases=('oa-logo',))
def fx_logo(f, j):
    u = U(f); p = logo_path(j)
    if not p: return
    def make():
        im = Image.open(p).convert('RGBA'); h = int(float(j.o.get('height', 56)) * u)
        return im.resize((max(1, int(im.width * h / im.height)), h), Image.LANCZOS)
    lg = j.keep('logo', make)
    paste(f, lg, f.W - 70 * u - lg.width, 236 * u, 0.92 * clamp(f.lt / 0.3))


# =============== the 17 ===============
@effect('phone-mockup', 'your video shrinks into a phone on a dark crimson-lit backdrop', aliases=('reel-frame',))
def fx_phone(f, j):
    W, H = f.W, f.H; u = U(f); k = out3(f.lt / 0.35) * smooth((j.d - f.lt) / 0.3)
    if k <= 0: return
    s = 1 - 0.3 * k; sw, sh = int(W * s), int(H * s); cx, cy = W / 2, H * 0.47
    x0, y0 = int(cx - sw / 2), int(cy - sh / 2)
    back = soft_copy(f, 12, 4) * (1 - 0.6 * k)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    glow = np.exp(-(((xx - cx) / (W * 0.6)) ** 2 + ((yy - cy) / (H * 0.45)) ** 2))[..., None]
    back = back + glow * np.float32(CRIMSON) / 255 * 0.45 * k
    screen = cv2.resize(f.img, (sw, sh), interpolation=cv2.INTER_AREA)
    bez = int(16 * u * k) + 1; r = int(70 * u * k) + 2
    body = rounded(sw + 2 * bez, sh + 2 * bez, r + bez, (14, 14, 16, 255), outline=(90, 90, 96, 255), width=max(2, int(3 * u)))
    out = back.copy(); tmp = Frame(); tmp.W, tmp.H, tmp.img, tmp.m = W, H, out, np.zeros((H, W), np.float32)
    paste_center(tmp, with_shadow(body, 30, 20, 0.7), cx, cy + 10 * u)
    mask = Image.new('L', (sw, sh), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, sw - 1, sh - 1], r, fill=255)
    ma = np.asarray(mask, np.float32)[..., None] / 255
    xs, ys, xe, ye = max(0, x0), max(0, y0), min(W, x0 + sw), min(H, y0 + sh)
    sl = (slice(ys - y0, ye - y0), slice(xs - x0, xe - x0))
    reg = tmp.img[ys:ye, xs:xe]; reg[:] = reg * (1 - ma[sl]) + screen[sl] * ma[sl]
    f.img = f.img * (1 - k) + tmp.img * k
    mm = np.zeros_like(f.m); mm[ys:ye, xs:xe] = (cv2.resize(f.m, (sw, sh)) * ma[..., 0])[sl]; f.m = mm
    f.fx, f.fy, f.fw = x0 + f.fx * s, y0 + f.fy * s, f.fw * s
    # island, side icons and handle
    isl = rounded(sw * 0.28, 34 * u, 17 * u, (0, 0, 0, 255)); paste_center(f, isl, cx, y0 + 34 * u, alpha=k)
    ic = 52 * u; ix = x0 + sw - 70 * u
    for n in range(3):
        y = y0 + sh * 0.55 + n * ic * 1.9; im = Image.new('RGBA', (int(ic), int(ic)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        if n == 0:
            d.ellipse([0, 0, ic * 0.55, ic * 0.55], fill=(255, 255, 255, 255)); d.ellipse([ic * 0.45, 0, ic, ic * 0.55], fill=(255, 255, 255, 255))
            d.polygon([(ic * 0.03, ic * 0.38), (ic * 0.97, ic * 0.38), (ic / 2, ic * 0.95)], fill=(255, 255, 255, 255))
        elif n == 1:
            d.rounded_rectangle([0, ic * 0.08, ic, ic * 0.75], ic * 0.3, outline=(255, 255, 255, 255), width=int(ic * 0.1))
            d.polygon([(ic * 0.25, ic * 0.7), (ic * 0.45, ic * 0.7), (ic * 0.2, ic * 0.98)], fill=(255, 255, 255, 255))
        else:
            d.polygon([(0, ic * 0.45), (ic, 0), (ic * 0.6, ic), (ic * 0.45, ic * 0.58)], outline=(255, 255, 255, 255), width=int(ic * 0.09))
        paste_center(f, with_shadow(im, 4, 2, 0.5), ix, y, alpha=k)
    av = Image.new('RGBA', (int(64 * u),) * 2, (0, 0, 0, 0)); ImageDraw.Draw(av).ellipse([0, 0, av.width - 1, av.height - 1], fill=CRIMSON + (255,))
    t = label('OA', 24 * u, 'head', WHITE); av.alpha_composite(t, ((av.width - t.width) // 2, (av.height - t.height) // 2))
    hy = y0 + sh - 120 * u
    paste(f, av, x0 + 34 * u, hy, k)
    paste(f, label(j.o.get('text', '@onealphaventures'), 34 * u, 'bodyb', WHITE, shadow=4), x0 + 110 * u, hy + 4 * u, k)


@effect('glass-type', 'a giant frosted-glass word behind you')
def fx_glass_type(f, j):
    W, H = f.W, f.H; u = U(f); al = fade_out(f, j); k = out3(f.lt / 0.45)
    word = str(j.o.get('text', 'SCALE'))
    tm = j.keep('tm', lambda: as_float(label_fit(word, W * 0.94, 'cond', 520 * u, color=WHITE))[..., 3]); th, tw = tm.shape
    cy = clamp(f.fy - f.fw * 0.1, H * 0.2, H * 0.4) + (1 - k) * 60 * u
    x0, y0 = int((W - tw) / 2), int(cy - th / 2)
    full = np.zeros((H, W), np.float32)
    ys, xs, ye, xe = max(0, y0), max(0, x0), min(H, y0 + th), min(W, x0 + tw)
    full[ys:ye, xs:xe] = tm[ys - y0:ye - y0, xs - x0:xe - x0]
    off = int(18 * u * (1 - 0.3 * math.sin(f.lt * 3)))
    refr = np.roll(np.roll(cv2.GaussianBlur(f.img, (0, 0), 22 * u), off, 1), -off // 2, 0)
    glass = np.clip(refr * 0.55 + 0.38 + np.float32(CRIMSON) / 255 * 0.10, 0, 1)
    inner = cv2.erode(full, np.ones((int(7 * u) | 1,) * 2, np.uint8)); rim = np.clip(full - inner, 0, 1)
    hi = np.clip(full - np.roll(np.roll(inner, int(6 * u), 0), int(6 * u), 1), 0, 1)
    sh = cv2.GaussianBlur(np.roll(full, int(16 * u), 0), (0, 0), 18 * u) * 0.4
    a = (1 - f.m) * al * k
    out = f.img * (1 - (sh * a)[..., None]); fa = (full * a)[..., None]
    out = out * (1 - fa) + glass * fa + (rim * 0.35 + hi * 0.55)[..., None] * a[..., None]
    f.img = np.clip(out, 0, 1)


@effect('headline-wall', 'news cards pile up on the wall behind your head, then a total pops in front')
def fx_headline_wall(f, j):
    W, H = f.W, f.H; u = U(f); al = fade_out(f, j)
    items = [x.split('::') for x in str(j.o.get('text', 'Grade-A warehouses in Oragadam::Industrial|Built-to-suit for global brands::Logistics|'
                                                 '45 minutes to Chennai port::Location|Backed by Sree Kailas Group::Trust|Solar-ready rooftops::ESG')).split('|')]
    def make(i):
        title, tag = (items[i % len(items)] + [''])[:2]
        dark = i % 3 == 1; bg = (CHARCOAL if dark else (250, 250, 250)); fg = WHITE if dark else INKY
        cw = int(W * 0.48); fnt = font('bodyx', cw * 0.08); lines, cur = [], ''
        for w in title.split():
            test = (cur + ' ' + w).strip()
            if fnt.getlength(test) > cw * 0.84 and cur: lines.append(cur); cur = w
            else: cur = test
        lines.append(cur); lh = cw * 0.095; chh = int(cw * 0.2 + lh * len(lines) + cw * 0.06)
        im = rounded(cw, chh, cw * 0.05, bg + (255,)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([cw * 0.08, cw * 0.06, cw * 0.08 + cw * 0.03, cw * 0.06 + cw * 0.03], cw * 0.015, fill=CRIMSON + (255,))
        d.text((cw * 0.14, cw * 0.075), tag.upper(), font=font('bodyb', cw * 0.04), fill=CRIMSON + (255,), anchor='lm')
        for n, ln in enumerate(lines): d.text((cw * 0.08, cw * 0.14 + n * lh), ln, font=fnt, fill=fg + (255,))
        return with_shadow(im, 14, 8, 0.45)
    n = int(j.o.get('count', 9))
    cards = j.keep('cards', lambda: [make(i) for i in range(n)])
    spots = j.keep('spots', lambda: [(random.Random(i * 31 + 3).uniform(0.22, 0.78), random.Random(i * 31 + 5).uniform(0.12, 0.42),
                                      random.Random(i * 31 + 7).uniform(-8, 8)) for i in range(n)])
    step = float(j.o.get('gap', 0.09))
    for i in range(n):
        t0 = i * step
        if f.lt < t0: break
        x, y, r = spots[i]; q = overshoot((f.lt - t0) / 0.22)
        paste_center(f, cards[i], x * W, y * H, lerp(0.55, 1, q), r, al * clamp((f.lt - t0) / 0.06), mode='behind')
    t1 = n * step + 0.1
    if f.lt > t1:
        a = label(str(j.o.get('total', '1.2M')), 96 * u, 'head9', WHITE); b = label(str(j.o.get('label', 'sq ft planned')), 34 * u, 'bodyb', WHITE)
        pw, ph = a.width + b.width + 34 * u, max(a.height, b.height) + 10 * u
        pill = rounded(pw, ph, ph * 0.3, CRIMSON + (245,))
        pill.alpha_composite(a, (int(10 * u), int((ph - a.height) / 2))); pill.alpha_composite(b, (int(a.width + 14 * u), int((ph - b.height) / 2)))
        paste_center(f, with_shadow(pill, 16, 8, 0.45), W / 2, max(f.fy + f.fw * 1.8, H * 0.6), lerp(0.6, 1, overshoot((f.lt - t1) / 0.3)), -3,
                     al * clamp((f.lt - t1) / 0.08), mode='noface')


@effect('chart-grow', 'a frosted card under your chin: crimson bars grow while the number counts up', aliases=('liquid-glass-graph',))
def fx_chart_grow(f, j):
    W, H = f.W, f.H; u = U(f); al = fade_out(f, j)
    card_room(f, room_k(f, j), float(j.o.get('room', 0.46)), 0.26)
    cw, chh = W * 0.86, W * 0.56
    top = clamp(f.fy + f.fw * 0.95, H * 0.36, H - 400 * u - chh); cy = top + chh / 2 + (1 - out3(f.lt / 0.35)) * 80 * u
    panel = frosted(f, soft_copy(f, 6, 3), W / 2 - cw / 2, cy - chh / 2, cw, chh, r=44 * u)
    if panel is None: return
    d = ImageDraw.Draw(panel)
    d.text((44 * u, 52 * u), str(j.o.get('text', 'LEASED AREA')).upper(), font=font('bodyb', 30 * u), fill=(200, 200, 205, 255), anchor='lm')
    raw = str(j.o.get('to', '850K')); num = float(''.join(ch for ch in raw if ch.isdigit() or ch == '.') or 0)
    suffix = ''.join(ch for ch in raw if not (ch.isdigit() or ch in '.,')); start = float(j.o.get('from', 0) or 0)
    p = out3((f.lt - 0.25) / max(0.5, j.d - 0.7)); val = lerp(start, num, p)
    txt = (f'{val:,.0f}' if num >= 10 else f'{val:.1f}') + suffix
    d.text((cw - 44 * u, 60 * u), txt, font=font('head9', 74 * u), fill=(255, 255, 255, 255), anchor='rm')
    col = hexrgb(j.o.get('color'), CRIMSON)
    heights = [float(x) for x in str(j.o.get('bars', '0.22|0.3|0.38|0.47|0.6|0.74|1.0')).split('|')]
    n = len(heights); bx0, bx1, base, maxh = 44 * u, cw - 44 * u, chh - 46 * u, chh - 170 * u
    bw = (bx1 - bx0) / n * 0.68
    d.line([(bx0, base), (bx1, base)], fill=(255, 255, 255, 60), width=max(1, int(2 * u)))
    for i, hgt in enumerate(heights):
        q = out3((f.lt - 0.25 - i * 0.08) / 0.45)
        if q <= 0: continue
        x = bx0 + (bx1 - bx0) * (i + 0.5) / n; bh = maxh * hgt * q
        shade = tuple(int(lerp(c * 0.55, c, (i + 1) / n)) for c in col) if i < n - 1 else CRIMSON_LIGHT
        d.rounded_rectangle([x - bw / 2, base - bh, x + bw / 2, base], int(10 * u), fill=shade + (255,))
    paste_center(f, with_shadow(panel, 22, 12, 0.5), W / 2, cy, alpha=al * clamp(f.lt / 0.12))


@effect('couch-wall', 'your reels fill the wall behind you while a frosted counter ticks up', aliases=('oa-couch-wall', 'profile-wall'), uses_cards=True)
def fx_couch_wall(f, j):
    W, H = f.W, f.H; u = U(f); al = fade_out(f, j)
    box = card_room(f, room_k(f, j), float(j.o.get('room', 0.40)), 0.40, fade_bottom=320 * u)
    est = 230 * u; counter_y = min(box[3] - est * 0.5, H - 420 * u - est)
    cols, gap = 3, 22 * u; tw = (W - 100 * u - (cols - 1) * gap) / cols; th = tw * 16 / 9
    for i in range(12):
        t0 = 0.12 + 0.05 * i
        if f.lt < t0 or not j.cards: break
        r, c = divmod(i, cols); x = 50 * u + c * (tw + gap) + tw / 2; y = 230 * u + r * (th + gap) + th / 2
        if y - th / 2 > counter_y: continue
        tile = j.keep(('t', i), lambda i=i: reel_tile(j.cards[i % len(j.cards)], int(tw), tint=tile_tint(i)))
        paste_center(f, tile, x, y, lerp(0.6, 1, overshoot((f.lt - t0) / 0.3)), 0, al * clamp((f.lt - t0) / 0.08), mode='behind')
    t1 = 0.35
    if f.lt > t1:
        k = out3((f.lt - t1) / 0.3)
        goal = float(str(j.o.get('count', 1200)).replace(',', ''))
        val = goal * out3((f.lt - t1) / max(0.4, j.d - t1 - 0.4))
        num = label(f'{int(val):,}', 116 * u, 'head9', WHITE); lab = label(str(j.o.get('label', 'site visits this month')), 38 * u, 'bodyb', (205, 205, 210))
        cw, ch = W - 140 * u, num.height + lab.height + 30 * u
        y = counter_y + (est - ch) / 2 + (1 - k) * 40 * u
        panel = frosted(f, soft_copy(f, 6, 3), 70 * u, y, cw, ch, r=40 * u)
        if panel is not None:
            ImageDraw.Draw(panel).rounded_rectangle([0, 0, 14 * u, ch], 7 * u, fill=CRIMSON + (255,))
            panel.alpha_composite(num, (int(40 * u), int(8 * u))); panel.alpha_composite(lab, (int(48 * u), int(num.height - 2 * u)))
            paste_center(f, with_shadow(panel, 16, 8, 0.5), 70 * u + cw / 2, y + ch / 2, alpha=al * k)


@effect('checklist', 'frosted pills pop in one by one, each ticked with a crimson check', aliases=('oa-checklist', 'todo'))
def fx_checklist(f, j):
    W, H = f.W, f.H; u = U(f); al = fade_out(f, j)
    card_room(f, room_k(f, j), float(j.o.get('room', 0.46)), 0.26)
    items = [x.split('::')[0] for x in str(j.o.get('text', 'Grade-A sheds|Near Chennai port|Built-to-suit|Solar rooftops')).split('|')]
    title = j.o.get('title', ''); n = len(items); bottom = H - 400 * u
    rows = n + (1 if title else 0); gap = 18 * u
    rh = clamp((bottom - (f.fy + f.fw * 0.85) - 30 * u) / rows - gap, 70 * u, 112 * u)
    y = bottom - rows * (rh + gap); blurred = soft_copy(f, 6, 3); fs = rh * 0.40; x0 = 70 * u
    if title:
        kt = overshoot(f.lt / 0.3); t = label(str(title).upper(), fs * 0.9, 'bodyx', WHITE)
        pw, ph = t.width + 40 * u, rh * 0.8
        pill = rounded(pw, ph, ph / 2, CRIMSON + (255,)); pill.alpha_composite(t, (int(20 * u), int((ph - t.height) / 2)))
        paste_center(f, with_shadow(pill, 12, 6, 0.45), x0 + pw / 2 - (1 - kt) * 40 * u, y + ph / 2, lerp(0.85, 1, kt), 0, al * clamp(f.lt / 0.1))
        y += rh + gap
    span = max(0.6, j.d - 0.7)
    for i, txt in enumerate(items):
        t0 = 0.3 + span * i / n
        if f.lt < t0: break
        k = overshoot((f.lt - t0) / 0.3); kc = out3((f.lt - t0 - 0.2) / 0.3)
        tim = label(txt, fs, 'bodyb', WHITE); ph = int(rh); pw = int(rh * 1.05 + tim.width + 30 * u)
        px = x0 - (1 - k) * 80 * u
        pill = frosted(f, blurred, px, y, pw, ph)
        if pill is None: continue
        d = ImageDraw.Draw(pill); cr = ph * 0.32; cx, cy = ph * 0.52, ph / 2
        if kc > 0:
            rr = cr * lerp(0.5, 1, overshoot(kc)); d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=CRIMSON + (255,))
            tick_path(d, cx, cy, rr, clamp((f.lt - t0 - 0.3) / 0.2))
        else:
            d.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], outline=(255, 255, 255, 110), width=max(2, int(3 * u)))
        pill.alpha_composite(tim, (int(ph), int((ph - tim.height) / 2)))
        paste_center(f, with_shadow(pill, 14, 8, 0.5), px + pw / 2, y + ph / 2 + 8 * u * (1 - k), alpha=al * clamp((f.lt - t0) / 0.1))
        y += rh + gap


@effect('cover-story', 'a magazine cover: crimson masthead behind your head, cover lines beside you', aliases=('oa-cover', 'cover-star'))
def fx_cover(f, j):
    W, H = f.W, f.H; u = U(f); k = out3(f.lt / 0.35); al = fade_out(f, j)
    card_room(f, room_k(f, j), float(j.o.get('room', 0.38)), 0.45)
    f.img = f.img * (1 - 0.4 * k) + punchy(f.img) * 0.4 * k
    col = hexrgb(j.o.get('color'), CRIMSON); title = str(j.o.get('text', 'ONEALPHA')).upper()
    mast = j.keep('m', lambda: label_fit(title, W * 0.9, 'cond', 600 * u, color=col))
    mh = mast.height; my = clamp(f.fy - f.fw * 0.95 + mh * 0.18 - mh / 2, 250 * u + mh / 2, H * 0.4)
    paste_center(f, mast, W / 2, my - (1 - k) * 60 * u, alpha=al * k, mode='behind')
    iss = j.keep('i', lambda: label(str(j.o.get('issue', 'THE GROWTH ISSUE  ·  2026')), 28 * u, 'mono', WHITE, shadow=3))
    paste(f, iss, 70 * u, my - mh / 2 - iss.height * 0.2, al * k, mode='behind')
    y = max(f.fy + f.fw * 0.9, H * 0.50)
    for n, ln in enumerate(str(j.o.get('lines', "Chennai's|next industrial|address")).split('|')):
        big = n == 0
        im = j.keep(('l', n), lambda ln=ln, big=big: label_fit(ln, W * 0.40, 'serif' if big else 'bodyx', (96 if big else 54) * u, color=WHITE, shadow=8))
        kj = out3((f.lt - 0.2 - 0.1 * n) / 0.3)
        paste(f, im, 60 * u - (1 - kj) * 60 * u, y, al * kj); y += im.height * 0.82
    def barcode():
        digits = str(j.o.get('barcode', '8901234567012')); bw, bh = int(W * 0.17), int(W * 0.095)
        im = Image.new('RGBA', (bw, bh), (255, 255, 255, 255)); d = ImageDraw.Draw(im)
        bars = [1 + int(ch) % 4 for ch in digits * 4]; x, unit = 10, max(1, (bw - 20) // (sum(bars) * 2))
        for n, b in enumerate(bars):
            if n % 2 == 0: d.rectangle([x, 6, x + b * unit - 1, bh - 22], fill=(0, 0, 0, 255))
            x += b * unit + unit
            if x > bw - 10: break
        d.text((bw / 2, bh - 4), digits, font=font('mono', bh * 0.16), fill=(0, 0, 0, 255), anchor='mb')
        return im
    bc = j.keep('b', barcode)
    paste(f, bc, W - 70 * u - bc.width, H - 420 * u - bc.height, al * k)


@effect('digital-zoom', 'a fast punch-in on your face with a little motion blur', aliases=('lean-in',))
def fx_digital_zoom(f, j):
    z = float(j.o.get('zoom', 1.5)); t_in = float(j.o.get('speed', 0.16))
    p = out3(f.lt / t_in) * smooth((j.d - f.lt) / 0.22)
    hit = clamp(1 - abs(f.lt - t_in) / 0.12)
    zoom_face(f, lerp(1, z, p) + 0.02 * math.sin(f.lt * 2.5), 0.40)
    if hit > 0:
        f.img = zoom_blur(f.img, f.fx, f.fy, 0.05 * hit, 5)
        dx = int(6 * U(f) * hit * math.sin(f.lt * 90)); f.img = np.roll(f.img, dx, 1)


@effect('green-screen', 'keys out the background (green or not) with a crimson wipe to a new place')
def fx_green_screen(f, j):
    W, H = f.W, f.H
    bg = scale_about(load_picture(f, j, 'bg'), 1.12 - 0.08 * out3(f.lt / j.d), W / 2, H / 2)
    a = key_alpha(f); p = smooth((f.lt - 0.25) / 0.6)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); edge = xx / W * 0.5 + (1 - yy / H) * 0.5
    reveal = np.clip((p * 1.3 - edge) / 0.04, 0, 1)[..., None]
    keyed = bg * (1 - a[..., None]) + f.img * a[..., None]
    out = f.img * (1 - reveal) + keyed * reveal
    line = (np.exp(-((p * 1.3 - edge - 0.02) / 0.008) ** 2) * (0 < p < 1))[..., None] * 0.9
    f.img = out * (1 - line) + np.float32(CRIMSON) / 255 * line; f.m = a


@effect('chroma-bg', 'the same key without the wipe: keeps you in the new place')
def fx_chroma_bg(f, j):
    a = key_alpha(f)[..., None]
    f.img = load_picture(f, j, 'bg') * (1 - a) + f.img * a; f.m = a[..., 0]


@effect('ui-world', 'frosted app widgets float around your head: stats, location, progress, a booking and a ring', aliases=('glass-widgets',))
def fx_ui_world(f, j):
    W, H = f.W, f.H; u = U(f); al = fade_out(f, j); blurred = soft_copy(f, 6, 3)
    bob = lambda i: 7 * u * math.sin(2 * math.pi * (f.lt * 0.6 + i * 0.21))
    def show(img, x, y, i, front=False):
        t0 = 0.08 * i
        if f.lt < t0 or img is None: return
        x = clamp(x, img.width / 2 + 30 * u, W - img.width / 2 - 30 * u); y = clamp(y, 330 * u + img.height / 2, H - 400 * u - img.height / 2)
        paste_center(f, with_shadow(img, 16, 8, 0.45), x, y + bob(i), lerp(0.6, 1, overshoot((f.lt - t0) / 0.3)), 0,
                     al * clamp((f.lt - t0) / 0.08), mode='noface' if front else 'behind')
    fx, fy, fw = f.fx, f.fy, f.fw
    # 1 stat tile
    w1, h1 = 330 * u, 220 * u; p1 = frosted(f, blurred, fx - fw * 1.6 - w1 / 2, fy - fw * 1.0 - h1 / 2, w1, h1, r=36 * u)
    if p1:
        d = ImageDraw.Draw(p1); d.text((28 * u, 30 * u), str(j.o.get('stat_label', 'SQ FT PLANNED')), font=font('bodyb', 24 * u), fill=(190, 190, 196, 255))
        d.text((28 * u, 70 * u), str(j.o.get('text', '1.2M')), font=font('head9', 92 * u), fill=(255, 255, 255, 255))
        d.rounded_rectangle([28 * u, h1 - 34 * u, 140 * u, h1 - 24 * u], 5 * u, fill=CRIMSON + (255,))
    show(p1, fx - fw * 1.6, fy - fw * 1.0, 0)
    # 2 location
    w2 = 140 * u + max(font('bodyb', 32 * u).getlength(str(j.o.get('place', 'Oragadam, Chennai'))), font('body', 26 * u).getlength(str(j.o.get('place_sub', '45 min to Chennai port')))); h2 = 150 * u; p2 = frosted(f, blurred, fx + fw * 1.6 - w2 / 2, fy - fw * 1.2 - h2 / 2, w2, h2, r=34 * u)
    if p2:
        d = ImageDraw.Draw(p2); cx, cy, r = 60 * u, h2 / 2 - 6 * u, 26 * u
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=CRIMSON + (255,)); d.polygon([(cx - r * 0.75, cy + r * 0.6), (cx + r * 0.75, cy + r * 0.6), (cx, cy + r * 1.9)], fill=CRIMSON + (255,))
        d.ellipse([cx - r * 0.38, cy - r * 0.38, cx + r * 0.38, cy + r * 0.38], fill=(255, 255, 255, 255))
        d.text((112 * u, 48 * u), str(j.o.get('place', 'Oragadam, Chennai')), font=font('bodyb', 32 * u), fill=(255, 255, 255, 255), anchor='lm')
        d.text((112 * u, 96 * u), str(j.o.get('place_sub', '45 min to Chennai port')), font=font('body', 26 * u), fill=(190, 190, 196, 255), anchor='lm')
    show(p2, fx + fw * 1.6, fy - fw * 1.2, 1)
    # 3 progress
    w3, h3 = 360 * u, 140 * u; p3 = frosted(f, blurred, 0, 0, w3, h3, r=32 * u)
    if p3:
        d = ImageDraw.Draw(p3); pr = float(j.o.get('progress', 0.78)) * out3((f.lt - 0.3) / 1.0)
        d.text((28 * u, 40 * u), str(j.o.get('progress_label', 'Leasing')), font=font('bodyb', 30 * u), fill=(255, 255, 255, 255), anchor='lm')
        d.text((w3 - 28 * u, 40 * u), f'{int(pr * 100)}%', font=font('head', 30 * u), fill=CRIMSON_LIGHT + (255,), anchor='rm')
        d.rounded_rectangle([28 * u, 86 * u, w3 - 28 * u, 106 * u], 10 * u, fill=(255, 255, 255, 40))
        d.rounded_rectangle([28 * u, 86 * u, 28 * u + (w3 - 56 * u) * max(pr, 0.03), 106 * u], 10 * u, fill=CRIMSON + (255,))
    show(p3, fx - fw * 1.7, fy + fw * 0.6, 2)
    # 4 booking notification
    w4, h4 = 400 * u, 110 * u; p4 = frosted(f, blurred, 0, 0, w4, h4)
    if p4:
        d = ImageDraw.Draw(p4); cx, cy, r = 56 * u, h4 / 2, 30 * u
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=CRIMSON + (255,)); tick_path(d, cx, cy, r, clamp((f.lt - 0.5) / 0.25))
        d.text((104 * u, h4 / 2), str(j.o.get('reply', 'Site visit booked')), font=font('bodyb', 32 * u), fill=(255, 255, 255, 255), anchor='lm')
    show(p4, fx + fw * 1.6, fy + fw * 0.4, 3)
    # 5 ring
    s5 = 210 * u; p5 = frosted(f, blurred, 0, 0, s5, s5, r=46 * u)
    if p5:
        d = ImageDraw.Draw(p5); pr = float(j.o.get('ring', 0.72)) * out3((f.lt - 0.4) / 1.0); m = 34 * u; lw = int(18 * u)
        d.arc([m, m, s5 - m, s5 - m], 0, 360, fill=(255, 255, 255, 40), width=lw)
        d.arc([m, m, s5 - m, s5 - m], -90, -90 + 360 * pr, fill=CRIMSON + (255,), width=lw)
        d.text((s5 / 2, s5 / 2), f'{int(pr * 100)}%', font=font('head', 40 * u), fill=(255, 255, 255, 255), anchor='mm')
    show(p5, fx + fw * 1.4, fy + fw * 1.7, 4)
    # 6 the pill, in front
    t = label('Edited by ', 30 * u, 'body', WHITE); t2 = label(str(j.o.get('pill', 'OneAlpha')), 30 * u, 'bodyx', CRIMSON_LIGHT)
    pw, ph = t.width + t2.width + 40 * u, 74 * u; p6 = frosted(f, blurred, 0, 0, pw, ph)
    if p6:
        p6.alpha_composite(t, (int(20 * u), int((ph - t.height) / 2))); p6.alpha_composite(t2, (int(20 * u + t.width), int((ph - t2.height) / 2)))
    show(p6, W / 2, H - 470 * u, 5, front=True)


@effect('vertigo', 'dolly zoom: the room rushes in while you stay the same size')
def fx_vertigo(f, j):
    W, H = f.W, f.H; s = 4
    small = cv2.resize(f.img, (W // s, H // s), interpolation=cv2.INTER_AREA)
    hole = cv2.dilate((cv2.resize(f.m, (W // s, H // s)) > 0.25).astype(np.uint8), np.ones((9, 9), np.uint8)) * 255
    fill = cv2.GaussianBlur(cv2.inpaint((small * 255).astype(np.uint8), hole, 6, cv2.INPAINT_TELEA).astype(np.float32) / 255, (0, 0), 2)
    hm = cv2.resize(hole, (W, H)).astype(np.float32)[..., None] / 255
    bg = f.img * (1 - hm) + cv2.resize(fill, (W, H), interpolation=cv2.INTER_CUBIC) * hm
    p = smooth(f.lt / max(0.3, j.d - 0.15)); z = lerp(1, float(j.o.get('zoom', 1.55)), p)
    back = zoom_blur(scale_about(bg, z, f.fx, f.fy + f.fw * 0.6), f.fx, f.fy, 0.025 * math.sin(math.pi * p))
    a = person_alpha(f)[..., None]
    f.img = back * (1 - a) + f.img * a
    darken_edges(f, 0.35 * math.sin(math.pi * clamp(f.lt / j.d)))


@effect('frame-break', 'the shot becomes a framed window and you break out of it')
def fx_frame_break(f, j):
    W, H = f.W, f.H; u = U(f); k = overshoot(f.lt / 0.35); al = clamp(f.lt / 0.15) * fade_out(f, j)
    def wall():
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        g = np.exp(-(((xx - W * 0.5) / (W * 0.7)) ** 2 + ((yy - H * 0.55) / (H * 0.45)) ** 2))[..., None]
        bg = np.float32(CHARCOAL) / 255 * (1 - g * 0.6) + np.float32(CRIMSON) / 255 * g * 0.6
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for n, wd in enumerate(str(j.o.get('text', 'BREAK|THE|FRAME')).split('|')):
            d.text((W / 2, H * (0.12 + 0.2 * n)), wd, font=font('cond', 300 * u), anchor='mt', fill=(255, 255, 255, 0), stroke_width=int(3 * u), stroke_fill=(255, 255, 255, 70))
        L = as_float(lay); return bg * (1 - L[..., 3:]) + L[..., :3] * L[..., 3:]
    bg = j.keep('wall', wall)
    x0, x1 = W * 0.1, W * 0.9; y0 = clamp(f.fy + f.fw * 0.75, H * 0.25, H * 0.6); y1 = min(H * 0.86, y0 + (x1 - x0) * 1.15)
    cx, cy, hw, hh = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 * k, (y1 - y0) / 2 * k
    win, rim = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32)
    if hw > 2 and hh > 2:
        pt = ((int(cx - hw), int(cy - hh)), (int(cx + hw), int(cy + hh)))
        cv2.rectangle(win, *pt, 1.0, -1); cv2.rectangle(rim, *pt, 1.0, int(16 * u))
    sh = cv2.GaussianBlur(np.roll(win + rim, int(20 * u), 0), (0, 0), 24 * u) * 0.6
    out = bg * (1 - sh[..., None]); out = out * (1 - win[..., None]) + f.img * win[..., None]
    out = out * (1 - rim[..., None]) + rim[..., None]
    a = (person_alpha(f, 2.4) * (1 - win))[..., None]
    out = out * (1 - a) + f.img * a
    f.img = f.img * (1 - al) + out * al


def torn_strip(w, h, color, seed):
    rnd = random.Random(seed); img = Image.new('RGBA', (w, h), (0, 0, 0, 0)); j = h * 0.06
    top = [(x, j + rnd.uniform(-1, 1) * j) for x in range(0, w + 18, 18)]
    bot = [(x, h - j + rnd.uniform(-1, 1) * j) for x in range(w + 18, -18, -18)]
    ImageDraw.Draw(img).polygon(top + bot, fill=color + (255,)); return img


@effect('paper-cut', 'you become a paper cut-out sticker on craft paper with torn crimson strips')
def fx_paper_cut(f, j):
    W, H = f.W, f.H; u = U(f); k = out3(f.lt / 0.25) * fade_out(f, j)
    def paper():
        n = cv2.GaussianBlur(np.random.default_rng(7).normal(0, 1, (H // 4, W // 4)).astype(np.float32), (0, 0), 1.2)
        return np.clip(np.float32(PAPER) / 255 + cv2.resize(n, (W, H))[..., None] * 0.025, 0, 1)
    bg = j.keep('paper', paper).copy()
    tmp = Frame(); tmp.W, tmp.H, tmp.img, tmp.m = W, H, bg, np.zeros((H, W), np.float32)
    for i, wd in enumerate(str(j.o.get('text', 'BUILT|TO SCALE')).split('|')[:2]):
        def strip(i=i, wd=wd):
            t = label_fit(wd, W * 0.82, 'cond', 330 * u, color=WHITE)
            s = torn_strip(int(W * 1.1), int(t.height * 0.92), CRIMSON if i == 0 else INKY, 11 + i)
            s.alpha_composite(t, ((s.width - t.width) // 2, (s.height - t.height) // 2)); return with_shadow(s, 10, 6, 0.4)
        kk = overshoot((f.lt - 0.08 * i) / 0.3)
        paste_center(tmp, j.keep(('s', i), strip), W / 2 + (1 - kk) * W * (1 if i else -1), H * (0.16, 0.30)[i], 1, (-3, 2.5)[i])
    rnd = random.Random(math.floor(f.lt * 12))  # stop-motion wobble at 12 fps
    M = cv2.getRotationMatrix2D((f.fx, f.fy + f.fw * 2), rnd.uniform(-1.6, 1.6) * k, 1.0)
    M[0, 2] += rnd.uniform(-4, 4) * u * k; M[1, 2] += rnd.uniform(-4, 4) * u * k
    img = cv2.warpAffine(f.img, M, (W, H), borderMode=cv2.BORDER_REFLECT)
    m = np.clip((cv2.GaussianBlur(cv2.warpAffine(f.m, M, (W, H)), (0, 0), 1.5) - 0.5) * 3 + 0.5, 0, 1)
    border = np.clip(cv2.GaussianBlur(cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(26 * u) | 1,) * 2)), (0, 0), 1.2) * 1.4, 0, 1)
    sh = cv2.GaussianBlur(np.roll(np.roll(border, int(14 * u), 0), int(10 * u), 1), (0, 0), 10 * u) * 0.45
    img = img * 0.6 + np.round(img * 10) / 10 * 0.4
    out = tmp.img * (1 - sh[..., None]); out = out * (1 - border[..., None]) + border[..., None]
    out = out * (1 - m[..., None]) + img * m[..., None]
    f.img = f.img * (1 - k) + out * k; f.m = m


@effect('orbit', 'your reels circle your head: in front at the bottom, behind you at the top', uses_cards=True)
def fx_orbit(f, j):
    if not j.cards: return
    W, H = f.W, f.H; al = fade_out(f, j) * clamp(f.lt / 0.25)
    n = int(j.o.get('count', 6)); speed = float(j.o.get('speed', 0.3)); size = float(j.o.get('size', 0.62))
    cx, cy = f.fx, f.fy + f.fw * 0.15; rx, ry = min(f.fw * 1.3, W * 0.36), f.fw * 0.55
    grow = out3(f.lt / 0.45)
    tw = max(40, int(f.fw * size)); tiles = j.keep(('tiles', tw), lambda: [reel_tile(j.cards[i % len(j.cards)], tw, tint=tile_tint(i)) for i in range(n)])
    order = []
    for i in range(n):
        th = 2 * math.pi * (i / n + speed * f.lt) + 0.3
        depth = math.sin(th)  # +1 front (low), -1 back (high)
        order.append((depth, i, cx + math.cos(th) * rx * grow, cy - 0.2 * f.fw + depth * ry * grow))
    for depth, i, x, y in sorted(order):
        sc = lerp(0.72, 1.12, (depth + 1) / 2) * grow
        paste_center(f, tiles[i], x, y, sc, -8 * math.cos(2 * math.pi * (i / n + speed * f.lt)), al, mode='noface' if depth > 0 else 'behind')


@effect('zoom-through', 'punch through your face into a b-roll shot and back out')
def fx_zoom_through(f, j):
    W, H = f.W, f.H; p = f.lt / j.d
    if p < 0.32:
        q = smooth(p / 0.32) ** 1.6
        f.img = zoom_blur(scale_about(f.img, 1 + q, f.fx, f.fy), f.fx, f.fy, 0.12 * q, 7) + q ** 6 * 0.6
    elif p < 0.8:
        q = out3((p - 0.32) / 0.3)
        img = scale_about(load_picture(f, j, 'bg'), (2 - q) * (1 + 0.05 * (p - 0.32)), W / 2, H * 0.45)
        f.img = zoom_blur(img, W / 2, H * 0.45, 0.12 * (1 - q), 7) + max(0, 1 - q * 4) * 0.6; f.m = np.zeros_like(f.m)
    else:
        q = out3((p - 0.8) / 0.2)
        f.img = zoom_blur(scale_about(f.img, 1.6 - 0.6 * q, f.fx, f.fy), f.fx, f.fy, 0.08 * (1 - q), 6)
    f.img = np.clip(f.img, 0, 1)


@effect('pull-back', 'the camera pulls back to reveal you on the big screen')
def fx_pull_back(f, j):
    W, H = f.W, f.H; u = U(f)
    if f.lt < 0.5: zoom_face(f, 1.8 - 0.8 * out3(f.lt / 0.5)); return
    q = smooth((f.lt - 0.5) / 0.8); s = 1 - 0.56 * q
    bg = load_picture(f, j, 'bg', focus_x=0.33)
    cx, cy = W / 2, lerp(H * 0.5, H * float(j.o.get('screen_y', 0.27)), q)
    iw, ih = int(W * s), int(H * s); x0, y0 = int(cx - iw / 2), int(cy - ih / 2)
    out = bg * lerp(1.0, 0.55, q)
    win = np.zeros((H, W), np.float32); cv2.rectangle(win, (x0, y0), (x0 + iw, y0 + ih), 1.0, -1)
    out = out + cv2.GaussianBlur(win, (0, 0), 60 * u)[..., None] * (np.float32([255, 220, 200]) / 255) * 0.35 * q
    xs, ys, xe, ye = max(0, x0), max(0, y0), min(W, x0 + iw), min(H, y0 + ih)
    out[ys:ye, xs:xe] = cv2.resize(f.img, (iw, ih), interpolation=cv2.INTER_AREA)[ys - y0:ye - y0, xs - x0:xe - x0]
    if q > 0.01: cv2.rectangle(out, (x0, y0), (x0 + iw, y0 + ih), (0.08, 0.08, 0.09), max(2, int(10 * u * q)))
    mm = np.zeros_like(f.m); mm[ys:ye, xs:xe] = cv2.resize(f.m, (iw, ih))[ys - y0:ye - y0, xs - x0:xe - x0]
    f.img, f.m = np.clip(out, 0, 1), mm
    f.fx, f.fy, f.fw = x0 + f.fx * s, y0 + f.fy * s, f.fw * s
    if q > 0.6:
        t = label(str(j.o.get('text', 'LIVE ON STAGE')), 44 * u, 'bodyx', WHITE)
        pill = rounded(t.width + 30 * u, t.height + 6 * u, (t.height + 6 * u) / 2, CRIMSON + (240,)); pill.alpha_composite(t, (int(15 * u), int(3 * u)))
        paste_center(f, with_shadow(pill, 10, 5, 0.5), cx, y0 + ih + 70 * u, lerp(0.6, 1, overshoot((q - 0.6) / 0.4)), 0, clamp((q - 0.6) / 0.1))


def wobble(pts, amt, seed):
    rnd = random.Random(seed); return [(x + rnd.uniform(-amt, amt), y + rnd.uniform(-amt, amt)) for x, y in pts]


def draw_partial(d, pts, frac, color, width):
    if frac <= 0 or len(pts) < 2: return
    n = max(2, int(len(pts) * clamp(frac)))
    d.line(pts[:n], fill=color, width=width, joint='curve')
    for x, y in (pts[0], pts[n - 1]): d.ellipse([x - width / 2, y - width / 2, x + width / 2, y + width / 2], fill=color)


@effect('doodle-boil', 'marker doodles round you that wobble like hand-drawn animation', aliases=('scribble',))
def fx_doodle_boil(f, j):
    W, H = f.W, f.H; u = U(f); al = fade_out(f, j)
    card_room(f, room_k(f, j), float(j.o.get('room', 0.36)), 0.42)
    col = hexrgb(j.o.get('color'), CRIMSON) + (255,); width = max(6, int(11 * u))
    boil = math.floor(f.lt * 8); jit = f.fw * 0.018
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    rx, ry = f.fw * 0.85, f.fw * 1.1; cx, cy = f.fx, f.fy - f.fw * 0.1
    ring = [(cx + rx * math.cos(a) * (1 + 0.05 * math.sin(3 * a + 1)), cy + ry * math.sin(a) * (1 + 0.04 * math.cos(2 * a)))
            for a in np.linspace(-2.2, -2.2 + 2 * math.pi * 1.07, 80)]
    draw_partial(d, wobble(ring, jit, boil), smooth(f.lt / 0.55), col, width)
    tx, ty = clamp(cx + rx * 0.55, W * 0.3, W * 0.7), min(H - 460 * u, cy + ry + f.fw * 0.75)
    end = (cx + rx * 0.45, cy + ry * 0.95)
    arrow = [(lerp(tx + f.fw * 0.1, end[0], s) + math.sin(s * math.pi) * f.fw * 0.22, lerp(ty - f.fw * 0.22, end[1], s)) for s in np.linspace(0, 1, 30)]
    ka = out3((f.lt - 0.45) / 0.3); draw_partial(d, wobble(arrow, jit, boil + 50), ka, col, width)
    if ka >= 0.99:
        (x1, y1), (x2, y2) = arrow[-6], arrow[-1]; ang = math.atan2(y2 - y1, x2 - x1); L = 44 * u
        for s in (2.5, -2.5):
            d.line([(x2, y2), (x2 - L * math.cos(ang + s * 0.25), y2 - L * math.sin(ang + s * 0.25))], fill=col, width=width)
    for n, (sx, sy) in enumerate(((cx - f.fw * 1.2, cy - f.fw * 0.9), (cx - f.fw * 1.1, cy + f.fw * 0.6), (cx + f.fw * 1.15, cy + f.fw * 0.4))):
        ks = overshoot((f.lt - 0.8 - 0.1 * n) / 0.25) * f.fw * 0.24
        if ks > 0:
            r = random.Random(boil * 7 + n); sx += r.uniform(-jit, jit); sy += r.uniform(-jit, jit)
            for a in (0, 60, 120):
                ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
                d.line([(sx - ks * ca, sy - ks * sa), (sx + ks * ca, sy + ks * sa)], fill=col, width=int(width * 0.8))
    L = as_float(lay)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dist = ((xx - f.fx) / (f.fw * 0.62)) ** 2 + ((yy - f.fy) / (f.fw * 0.88)) ** 2
    L[..., 3] *= np.clip((dist - 1) / 0.35, 0, 1)  # never draw on the face
    paste(f, L, 0, 0, al)
    if f.lt > 0.7:
        t = j.keep('t', lambda: label(str(j.o.get('text', "that's us!")), 72 * u, 'marker', col[:3], shadow=6))
        paste_center(f, t, tx, ty - t.height * 0.15, lerp(0.7, 1, overshoot((f.lt - 0.7) / 0.3)), random.Random(boil).uniform(4, 9), al, mode='noface')


# =============== lighting looks ===============
# Each look relights the shot from the person mask and the face: (wall light, wall tint, person light, person tint, extras).
LOOKS = {
    'spotlight':   dict(wall=0.18, wt=(1.0, 0.97, 0.95), body=0.95, bt=(1.0, 0.95, 0.92), spot=(0.55, 1.35), shadow=0.6),
    'backlight':   dict(wall=1.35, wt=(1.0, 0.72, 0.45), body=0.55, bt=(0.9, 0.62, 0.5), glow=(1.0, 0.65, 0.35), rim=(1.0, 0.75, 0.45)),
    'blue-hour':   dict(wall=0.62, wt=(0.55, 0.62, 0.95), body=0.62, bt=(0.6, 0.6, 0.9)),
    'neon':        dict(wall=0.45, wt=(0.75, 0.55, 0.9), body=0.55, bt=(0.85, 0.55, 0.85), neon=(1.0, 0.1, 0.65)),
    'top-light':   dict(wall=0.32, wt=(0.85, 0.85, 0.95), body=0.7, bt=(1.0, 0.95, 0.9), dir=(0, -1)),
    'side-light':  dict(wall=0.5, wt=(0.75, 0.82, 0.9), body=0.85, bt=(0.95, 0.95, 1.0), dir=(-1, 0)),
    'tungsten':    dict(wall=0.65, wt=(1.0, 0.6, 0.38), body=0.8, bt=(1.0, 0.62, 0.42)),
    'under-light': dict(wall=0.3, wt=(0.8, 0.65, 0.6), body=0.8, bt=(1.0, 0.85, 0.75), dir=(0, 1), shadow=0.55, cast=(0, -1)),
    'low-key':     dict(wall=0.22, wt=(0.85, 0.85, 0.9), body=0.55, bt=(1.0, 0.95, 0.95), dir=(-1, 0)),
    'high-key':    dict(wall=1.45, wt=(1.0, 1.0, 1.02), body=1.25, bt=(1.0, 0.98, 0.98), flat=0.45),
    'noir':        dict(wall=0.75, wt=(1, 1, 1), body=0.8, bt=(1, 1, 1), blinds=0.75, bw=True, contrast=1.35),
    'silhouette':  dict(wash=0.55, wall=1.5, wt=(1.0, 1.0, 1.0), body=0.12, bt=(0.8, 0.8, 0.85)),
    'rim-light':   dict(wall=0.4, wt=(0.75, 0.7, 0.85), body=0.25, bt=(0.8, 0.75, 0.9), glow=(0.9, 0.85, 1.0), rim=(1.0, 0.95, 1.0)),
    'rembrandt':   dict(wall=0.45, wt=(0.9, 0.72, 0.62), body=0.8, bt=(1.0, 0.82, 0.7), dir=(-1, -0.5), hard=True),
    'moonlight':   dict(wall=0.65, wt=(0.2, 0.5, 1.0), body=0.6, bt=(0.35, 0.55, 1.0), blinds=0.45),
    'flashlight':  dict(wall=0.15, wt=(1, 1, 1), body=1.05, bt=(1, 1, 1), spot=(0.75, 1.6), shadow=0.85, cast=(1, 0)),
    'screen-light': dict(wall=0.38, wt=(0.6, 0.7, 0.85), body=0.75, bt=(0.7, 0.85, 1.05), dir=(0, 0.6)),
    'hard-light':  dict(wall=1.15, wt=(1.0, 1.0, 1.02), body=1.05, bt=(1, 1, 1), blinds=0.55, contrast=1.15),
    'golden-hour': dict(wall=1.0, wt=(1.0, 0.75, 0.55), body=0.95, bt=(1.0, 0.78, 0.6), blinds=0.35, glow=(1.0, 0.7, 0.4)),
    'crimson':     dict(wall=0.4, wt=(0.95, 0.35, 0.35), body=0.7, bt=(1.0, 0.75, 0.72), neon=(0.71, 0.1, 0.11), dir=(1, 0)),
}
LOOK_ALIASES = {'blue': 'blue-hour', 'top': 'top-light', 'side': 'side-light', 'under': 'under-light', 'lowkey': 'low-key',
                'highkey': 'high-key', 'rim': 'rim-light', 'moon': 'moonlight', 'flash': 'flashlight', 'screen': 'screen-light',
                'hard': 'hard-light', 'golden': 'golden-hour', 'back': 'backlight', 'spot': 'spotlight', 'brand': 'crimson'}


def _look(name):
    n = str(name).lower().replace(' ', '-').replace('_', '-')
    n = LOOK_ALIASES.get(n, n)
    if n not in LOOKS: raise SystemExit(f'Unknown look "{name}". Looks: {", ".join(LOOKS)}')
    return n, LOOKS[n]


def relight(f, L, j):
    W, H = f.W, f.H; u = U(f); fw = max(f.fw, 40 * u)
    img = f.img
    if L.get('bw'): img = np.repeat((img @ np.float32([0.3, 0.59, 0.11]))[..., None], 3, 2)
    P = person_alpha(f, 1.6); Pb = cv2.GaussianBlur(P, (0, 0), 6 * u)[..., None]
    yy, xx = j.keep(('grid', W, H), lambda: tuple(np.mgrid[0:H, 0:W].astype(np.float32)))
    wall = np.float32(L['wt']) * L['wall']; body = np.float32(L['bt']) * L['body']
    light = wall * (1 - Pb) + body * Pb                          # per-pixel multiplier
    add = np.zeros_like(img)
    if 'dir' in L:                                               # directional key across the person
        dx, dy = L['dir']; g = ((xx - f.fx) * dx + (yy - f.fy) * dy) / (fw * (0.55 if L.get('hard') else 1.1))
        side = np.clip(0.5 + g, 0, 1)
        if not L.get('hard'): side = side * side * (3 - 2 * side)
        light = light * (1 - Pb) + light * Pb * (0.25 + 1.05 * side[..., None])
    if 'spot' in L:                                              # circle of light on the wall behind
        r, gain = L['spot']; cx, cy = f.fx, f.fy + fw * 0.9; R = W * r
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / R
        disc = np.clip((1 - d) * 18, 0, 1)[..., None]
        light = light * (1 - disc * (1 - Pb)) + np.float32(L['wt']) * gain * disc * (1 - Pb)
    if L.get('shadow'):                                          # hard cast shadow of the person on the wall
        cdx, cdy = L.get('cast', (0.6, 0)); M = np.float32([[1.04, 0, cdx * fw * 1.4 - 0.02 * W], [0, 1.04, cdy * fw * 1.2 - 0.02 * H]])
        sh = cv2.GaussianBlur(cv2.warpAffine(P, M, (W, H)), (0, 0), 3 * u)[..., None] * (1 - Pb)
        light = light * (1 - sh * L['shadow'])
    if 'blinds' in L:                                            # window-blind stripes falling diagonally
        k = L['blinds']; ph = (xx * 0.55 + yy) / (78 * u)
        st = j.keep(('blinds', W, H), lambda: cv2.GaussianBlur(np.clip((np.sin(ph * math.pi) + 0.25) * 1.6, 0, 1), (0, 0), 5 * u))
        win = np.clip((xx / W - 0.15) * 2.5, 0, 1); win = win * win * (3 - 2 * win)
        light = light * (1 - k * win[..., None] * (1 - st[..., None]) * (0.7 - 0.25 * Pb)) + k * 0.3 * (win * st)[..., None]
    if 'glow' in L:                                              # soft glow behind the head
        g = np.exp(-(((xx - f.fx) / (fw * 2.6)) ** 2 + ((yy - f.fy - fw * 0.8) / (fw * 3.4)) ** 2))[..., None]
        add += g * (1 - Pb) * np.float32(L['glow']) * 0.55
    if 'rim' in L:                                               # bright edge around the person
        edge = np.clip(P - cv2.erode(P, np.ones((int(9 * u) | 1,) * 2, np.uint8)), 0, 1)
        add += cv2.GaussianBlur(edge, (0, 0), 2.5 * u)[..., None] * np.float32(L['rim']) * 0.9
    if 'neon' in L:                                              # coloured tube light from the left
        g = np.exp(-((xx - W * 0.02) / (W * 0.28)) ** 2)[..., None]
        add += g * np.float32(L['neon']) * (0.75 * (1 - Pb) + 0.45 * Pb)
        light = light * (1 - g * 0.3)
    if 'wash' in L: add += (1 - Pb) * L['wash']
    if 'flat' in L:
        img = img * (1 - L['flat']) + img.mean((0, 1)) * L['flat'] * 0.4 + img * L['flat'] * 0.6
    out = img * light + add
    c = L.get('contrast', 1.0)
    if c != 1.0: out = (out - 0.45) * c + 0.45
    return np.clip(out, 0, 1)


@effect('lighting', 'relights the shot with a named lighting look (spotlight, neon, noir, golden hour, crimson and 15 more); look=name, title=1 adds a label')
def fx_lighting(f, j):
    name, L = _look(j.o.get('look', 'spotlight'))
    fd = float(j.o.get('fade', 0.12))
    a = 1.0 if fd <= 0 else smooth(f.lt / fd) * (smooth((j.d - f.lt) / fd) if str(j.o.get('fade_out', 1)) != '0' else 1)
    lit = relight(f, L, j)
    f.img = f.img + (lit - f.img) * a
    if str(j.o.get('title', '0')) not in ('0', '', 'false'):
        u = U(f); txt = str(j.o.get('text') or name.replace('-', ' ')).upper()
        num = str(j.o.get('num', ''))
        p = label(txt, 54 * u, 'head', WHITE, shadow=int(5 * u))
        paste(f, p, 70 * u, 250 * u, a)
        if num: paste(f, label(num, 26 * u, 'mono', (220, 220, 224), shadow=int(3 * u)), 74 * u, 222 * u, a)
