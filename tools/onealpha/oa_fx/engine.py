"""OneAlpha effects engine: tracking, compositing helpers and the render pipeline.

Standalone. Uses only open-licence parts:
  MediaPipe (Apache 2.0) for the person cut-out and face detection,
  OpenCV, NumPy, Pillow, ffmpeg, and SIL OFL / Apache fonts in ./fonts.
"""
import argparse, json, math, os, random, subprocess, sys

import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))

# ---------- brand ----------
CRIMSON = (181, 25, 29)
CRIMSON_LIGHT = (216, 52, 58)
SLATE = (102, 102, 102)
WHITE = (255, 255, 255)
GLASS = (20, 23, 26)          # rgba(20, 23, 26, 0.8)
CHARCOAL = (25, 25, 25)
SURFACE = (50, 50, 49)
PAPER = (240, 233, 220)
INKY = (24, 24, 26)

FONT_FILES = {
    'head': ('Unbounded.ttf', 800), 'head9': ('Unbounded.ttf', 900), 'headm': ('Unbounded.ttf', 600),
    'body': ('Inter.ttf', 500), 'bodyb': ('Inter.ttf', 750), 'bodyx': ('Inter.ttf', 850),
    'cond': ('Anton-Regular.ttf', None), 'serif': ('InstrumentSerif-Italic.ttf', None),
    'mono': ('SpaceMono-Bold.ttf', None), 'marker': ('PermanentMarker-Regular.ttf', None),
}
_fonts = {}


def font(kind, size):
    key = (kind, max(6, int(size)))
    if key not in _fonts:
        fn, wght = FONT_FILES[kind]
        f = ImageFont.truetype(os.path.join(ROOT, 'fonts', fn), key[1])
        if wght:
            try:
                axes = f.get_variation_axes(); vals = []
                for a in axes:
                    nm = a.get('name', b'')
                    nm = nm.decode() if isinstance(nm, bytes) else str(nm)
                    vals.append(wght if 'eight' in nm or nm.lower().startswith('wght') else a.get('default', a['minimum']))
                f.set_variation_by_axes(vals)
            except Exception:
                pass
        _fonts[key] = f
    return _fonts[key]


# ---------- registry ----------
EFFECTS, ALIASES = {}, {}


def effect(name, desc, aliases=(), uses_cards=False):
    def reg(fn):
        fn.desc, fn.uses_cards = desc, uses_cards
        EFFECTS[name] = fn
        for a in aliases: ALIASES[a] = name
        return fn
    return reg


class Frame:
    """What an effect works on: the frame (float RGB 0..1), the person mask and the face."""
    pass


class Job:
    def __init__(self, d):
        self.name = d['fx']; self.start = float(d['start']); self.end = float(d['end'])
        self.d = max(0.05, self.end - self.start)
        self.o = {k: v for k, v in d.items() if k not in ('fx', 'start', 'end')}
        self.memo, self.cards = {}, []

    def keep(self, key, make):
        if key not in self.memo: self.memo[key] = make()
        return self.memo[key]


# ---------- maths and easing ----------
def clamp(x, lo=0.0, hi=1.0): return lo if x < lo else hi if x > hi else x
def smooth(x): x = clamp(x); return x * x * (3 - 2 * x)
def out3(x): x = clamp(x); return 1 - (1 - x) ** 3
def overshoot(x, s=1.6): x = clamp(x) - 1; return 1 + x * x * ((s + 1) * x + s)
def lerp(a, b, t): return a + (b - a) * t
def fade_out(f, j, t=0.2): return clamp((j.d - f.lt) / t)


def hexrgb(v, default):
    if v is None: return default
    if isinstance(v, (list, tuple)): return tuple(int(x) for x in v[:3])
    v = str(v).lstrip('#'); return tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))


# ---------- drawing ----------
def as_float(im): return np.asarray(im.convert('RGBA'), np.float32) / 255.0


def label(s, size, kind='head', color=WHITE, shadow=0, outline=0, outline_color=(0, 0, 0)):
    """Text rendered tight on a transparent image, with an optional soft drop shadow."""
    f = font(kind, size)
    l, t, r, b = f.getbbox(s, stroke_width=outline)
    pad = int(size * 0.15 + shadow * 2) + 3
    w, h = r - l + 2 * pad, b - t + 2 * pad
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    org = (pad - l, pad - t)
    if shadow:
        sh = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((org[0], org[1] + shadow * 0.4), s, font=f, fill=(0, 0, 0, 170), stroke_width=outline)
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(shadow)))
    ImageDraw.Draw(img).text(org, s, font=f, fill=tuple(color) + (255,), stroke_width=outline, stroke_fill=tuple(outline_color) + (255,))
    return img


def label_fit(s, max_w, kind='head', size=300, **kw):
    while size > 8 and font(kind, size).getlength(s) > max_w: size *= 0.94
    return label(s, size, kind, **kw)


def rounded(w, h, r, fill, outline=None, width=0):
    img = Image.new('RGBA', (max(1, int(w)), max(1, int(h))), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle([0, 0, int(w) - 1, int(h) - 1], int(r), fill=fill, outline=outline, width=width)
    return img


def with_shadow(img, blur=16, dy=10, strength=0.5):
    """Returns the image on a larger canvas with a soft shadow under it (the extra margin is `pad`)."""
    pad = int(blur * 2 + abs(dy))
    out = Image.new('RGBA', (img.width + 2 * pad, img.height + 2 * pad), (0, 0, 0, 0))
    a = np.asarray(img.split()[3], np.float32) * strength
    sh = Image.new('RGBA', img.size, (0, 0, 0, 0)); sh.putalpha(Image.fromarray(a.astype(np.uint8)))
    out.alpha_composite(sh, (pad, pad + int(dy)))
    out = out.filter(ImageFilter.GaussianBlur(blur))
    out.alpha_composite(img, (pad, pad))
    return out


def paste(f, layer, x, y, alpha=1.0, mode='front'):
    """Alpha-blend `layer` (PIL RGBA or float array) onto f.img with its top-left at (x, y).
    mode 'front': over everything. 'behind': hidden where the person is. 'noface': hidden only over the face."""
    L = as_float(layer) if isinstance(layer, Image.Image) else layer
    if alpha <= 0: return
    h, w = L.shape[:2]; x, y = int(round(x)), int(round(y))
    x0, y0, x1, y1 = max(0, x), max(0, y), min(f.W, x + w), min(f.H, y + h)
    if x1 <= x0 or y1 <= y0: return
    L = L[y0 - y:y1 - y, x0 - x:x1 - x]
    a = L[..., 3] * alpha
    if mode == 'behind':
        a = a * (1 - f.m[y0:y1, x0:x1])
    elif mode == 'noface':
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        d = ((xx - f.fx) / (f.fw * 0.75)) ** 2 + ((yy - f.fy) / (f.fw * 1.05)) ** 2
        a = a * np.clip(d - 0.8, 0, 1)
    region = f.img[y0:y1, x0:x1]
    region += (L[..., :3] - region) * a[..., None]


def paste_center(f, img, cx, cy, scale=1.0, angle=0.0, alpha=1.0, mode='front'):
    if scale < 0.01 or alpha <= 0: return
    if abs(scale - 1) > 0.004:
        img = img.resize((max(1, round(img.width * scale)), max(1, round(img.height * scale))), Image.BILINEAR)
    if abs(angle) > 0.05: img = img.rotate(angle, Image.BICUBIC, expand=True)
    paste(f, img, cx - img.width / 2, cy - img.height / 2, alpha, mode)


def zoom_to(f, zoom, cx, cy):
    """Scale the whole frame (and mask and face) about a point, keeping the view inside the frame. Max 2x."""
    z = min(max(zoom, 1.0), 2.0)
    if z < 1.003: return
    vw, vh = f.W / z, f.H / z
    left = clamp(cx - vw / 2, 0, f.W - vw); top = clamp(cy - vh / 2, 0, f.H - vh)
    M = np.float32([[z, 0, -left * z], [0, z, -top * z]])
    f.img = cv2.warpAffine(f.img, M, (f.W, f.H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    f.m = cv2.warpAffine(f.m, M, (f.W, f.H), flags=cv2.INTER_LINEAR)
    f.fx, f.fy, f.fw = (f.fx - left) * z, (f.fy - top) * z, f.fw * z


def zoom_face(f, zoom, eye_line=0.38):
    z = min(zoom, 2.0)
    zoom_to(f, z, f.fx, f.fy + (f.H / z) * (0.5 - eye_line))


def scale_about(img, z, cx, cy, border=cv2.BORDER_REFLECT):
    H, W = img.shape[:2]
    return cv2.warpAffine(img, np.float32([[z, 0, cx * (1 - z)], [0, z, cy * (1 - z)]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=border)


def zoom_blur(img, cx, cy, amount, steps=6):
    if amount < 0.003: return img
    acc = img.copy()
    for i in range(1, steps): acc += scale_about(img, 1 + amount * i / steps, cx, cy)
    return acc / steps


def punchy(img, amt=1.0):
    """More saturation and contrast (a 'magazine' look)."""
    g = img.mean(axis=2, keepdims=True)
    o = g + (img - g) * (1 + 0.3 * amt)
    return np.clip((o - 0.5) * (1 + 0.1 * amt) + 0.5, 0, 1)


def darken_edges(f, amount):
    if amount <= 0: return
    key = ('vig', f.W, f.H)
    if key not in _cache:
        yy, xx = np.mgrid[0:f.H, 0:f.W].astype(np.float32)
        _cache[key] = np.clip(((xx / f.W - 0.5) / 0.7) ** 2 + ((yy / f.H - 0.5) / 0.65) ** 2, 0, 1)
    f.img *= (1 - amount * _cache[key])[..., None]


_cache = {}


def soft_copy(f, scale=8, sigma=3):
    """A cheap, heavily blurred copy of the current frame (for frosted glass)."""
    small = cv2.resize(f.img, (max(2, f.W // scale), max(2, f.H // scale)), interpolation=cv2.INTER_AREA)
    return cv2.resize(cv2.GaussianBlur(small, (0, 0), sigma), (f.W, f.H), interpolation=cv2.INTER_LINEAR)


def frosted(f, blurred, x, y, w, h, r=None, tint=GLASS, opacity=0.8, edge=36):
    """A frosted-glass panel: the blurred frame behind it, tinted (OneAlpha Dark Frosted Glass by default)."""
    x, y, w, h = int(x), int(y), int(w), int(h); r = h / 2 if r is None else r
    if w < 2 or h < 2: return None
    back = np.zeros((h, w, 3), np.float32)
    x0, y0, x1, y1 = max(0, x), max(0, y), min(f.W, x + w), min(f.H, y + h)
    if x1 > x0 and y1 > y0: back[y0 - y:y1 - y, x0 - x:x1 - x] = blurred[y0:y1, x0:x1]
    body = back * (1 - opacity) + np.float32(tint) / 255 * opacity
    img = Image.fromarray((np.clip(body, 0, 1) * 255).astype(np.uint8)).convert('RGBA')
    mask = Image.new('L', (w, h), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], int(r), fill=255)
    img.putalpha(mask)
    ImageDraw.Draw(img).rounded_rectangle([1, 1, w - 2, h - 2], int(r), outline=(255, 255, 255, edge), width=2)
    return img


def reel_tile(img, w, radius=0.08, tint=None):
    """A 9:16 rounded tile of a picture, with a shadow."""
    h = int(w * 16 / 9); src = img.convert('RGB')
    s = max(w / src.width, h / src.height)
    src = src.resize((max(w, int(src.width * s) + 1), max(h, int(src.height * s) + 1)), Image.LANCZOS)
    l, t = (src.width - w) // 2, (src.height - h) // 3
    tile = src.crop((l, t, l + w, t + h))
    if tint is not None:
        a = np.asarray(tile, np.float32) / 255
        a = np.clip(a * (1 - tint[1]) + np.float32(tint[0]) / 255 * tint[1], 0, 1)
        tile = Image.fromarray((a * 255).astype(np.uint8))
    tile = tile.convert('RGBA')
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], int(w * radius), fill=255)
    tile.putalpha(m)
    return with_shadow(tile, blur=max(6, w // 18), dy=w // 25, strength=0.55)


def tile_tint(i):
    return [None, (CRIMSON, 0.18), (CHARCOAL, 0.35), (WHITE, 0.10), (SLATE, 0.25)][i % 5]


def load_picture(f, j, key='bg', focus_x=0.5):
    """Option `key` (an image or a video) cropped to fill the frame; a brand gradient if missing."""
    def make():
        p = j.o.get(key); im = None
        if p and str(p).lower().endswith(('.mp4', '.mov', '.webm', '.m4v')):
            cap = cv2.VideoCapture(p); cap.set(cv2.CAP_PROP_POS_MSEC, float(j.o.get('bg_at', 1.0)) * 1000)
            ok, fr = cap.read(); cap.release()
            if ok: im = cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)
        elif p and os.path.exists(p):
            im = np.asarray(Image.open(p).convert('RGB'))
        if im is None:
            t = np.linspace(0, 1, f.H, dtype=np.float32)[:, None, None]
            return np.ones((f.H, f.W, 3), np.float32) * (np.float32(CHARCOAL) / 255 * (1 - t) + np.float32(CRIMSON) / 255 * 0.5 * t)
        h, w = im.shape[:2]; s = max(f.W / w, f.H / h)
        im = cv2.resize(im, (int(w * s) + 1, int(h * s) + 1), interpolation=cv2.INTER_AREA)
        fx_ = float(j.o.get('focus_x', focus_x))
        x0 = int(clamp(im.shape[1] * fx_ - f.W / 2, 0, im.shape[1] - f.W)); y0 = (im.shape[0] - f.H) // 2
        return im[y0:y0 + f.H, x0:x0 + f.W].astype(np.float32) / 255
    return j.keep('pic_' + key, make)


# ---------- tracking ----------
class Tracker:
    """Person mask (MediaPipe selfie segmenter) and face box (MediaPipe BlazeFace), per frame."""

    def __init__(self):
        import mediapipe as mp
        from mediapipe.tasks.python import vision, BaseOptions
        self.mp = mp
        models = os.path.join(ROOT, 'models')
        self.seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
            base_options=BaseOptions(model_asset_path=os.path.join(models, 'selfie_segmenter.tflite')),
            running_mode=vision.RunningMode.VIDEO, output_confidence_masks=True, output_category_mask=False))
        self.det = vision.FaceDetector.create_from_options(vision.FaceDetectorOptions(
            base_options=BaseOptions(model_asset_path=os.path.join(models, 'blaze_face_short_range.tflite')),
            running_mode=vision.RunningMode.VIDEO, min_detection_confidence=0.5))
        self.last = None; self.ts = -1

    def reset(self): self.last = None

    def __call__(self, rgb, ms):
        ms = max(ms, self.ts + 1); self.ts = ms
        img = self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))
        masks = self.seg.segment_for_video(img, ms).confidence_masks
        m = np.squeeze(masks[0].numpy_view()).astype(np.float32)
        if m.shape != rgb.shape[:2]: m = cv2.resize(m, (rgb.shape[1], rgb.shape[0]))
        # tidy the edge: a light blur, then a contrast curve; then a little temporal smoothing
        m = np.clip((cv2.GaussianBlur(m, (0, 0), 1.0) - 0.5) * 1.8 + 0.5, 0, 1)
        if self.last is not None: m = 0.7 * m + 0.3 * self.last
        self.last = m
        face = None
        res = self.det.detect_for_video(img, ms)
        if res.detections:
            b = max(res.detections, key=lambda d: d.bounding_box.width * d.bounding_box.height).bounding_box
            face = (b.origin_x + b.width / 2, b.origin_y + b.height * 0.55, b.width * 1.1)
        else:  # no face found: guess from the top of the person mask
            rows = np.where((m > 0.5).mean(axis=1) > 0.01)[0]
            if len(rows):
                top = rows[0]; band = m[top:top + max(4, m.shape[0] // 14)] > 0.5
                cols = np.where(band.any(axis=0))[0]
                if len(cols): w = max(8.0, (cols[-1] - cols[0]) * 0.75); face = (float(cols.mean()), top + w * 0.75, w)
        return (m * 255).astype(np.uint8), face


def steady(points, fps, window=0.25):
    """Fill gaps and smooth a face track with a centred moving average (no lag)."""
    n = len(points); good = [i for i, p in enumerate(points) if p is not None]
    if not good: return None
    arr = np.zeros((n, 3))
    for k in range(3):
        arr[:, k] = np.interp(np.arange(n), good, [points[i][k] for i in good])
    r = max(1, int(fps * window / 2)); kern = np.ones(2 * r + 1) / (2 * r + 1)
    padded = np.pad(arr, ((r, r), (0, 0)), mode='edge')
    return np.stack([np.convolve(padded[:, k], kern, mode='valid') for k in range(3)], axis=1)


# ---------- video io ----------
def probe(path):
    out = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-print_format', 'json', '-show_streams', '-show_format', path],
                                    capture_output=True, text=True, check=True).stdout)
    v = next(s for s in out['streams'] if s['codec_type'] == 'video')
    num, den = (int(x) for x in v.get('avg_frame_rate', '30/1').split('/')); fps = num / den if den else 30.0
    w, h = int(v['width']), int(v['height'])
    rot = int((v.get('tags') or {}).get('rotate', 0) or 0)
    for sd in v.get('side_data_list', []) or []:
        if 'rotation' in sd: rot = int(sd['rotation'])
    if abs(rot) in (90, 270): w, h = h, w
    return fps, float(out['format']['duration']), w, h


def frames(path, w, h, fps):
    p = subprocess.Popen(['ffmpeg', '-v', 'quiet', '-i', path, '-vf', f'scale={w}:{h}:flags=bicubic,fps={fps}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         stdout=subprocess.PIPE)
    n = w * h * 3
    while True:
        buf = p.stdout.read(n)
        if len(buf) < n: break
        yield np.frombuffer(buf, np.uint8).reshape(h, w, 3)
    p.stdout.close(); p.wait()


def load_cards(folder, fallback):
    out = []
    if folder and os.path.isdir(folder):
        for name in sorted(os.listdir(folder)):
            p = os.path.join(folder, name); ext = name.lower().rsplit('.', 1)[-1]
            if ext in ('jpg', 'jpeg', 'png', 'webp'): out.append(Image.open(p).convert('RGB'))
            elif ext in ('mp4', 'mov', 'm4v', 'webm'):
                cap = cv2.VideoCapture(p); cap.set(cv2.CAP_PROP_POS_MSEC, 1000); ok, fr = cap.read(); cap.release()
                if ok: out.append(Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)))
    return out or fallback


# ---------- pipeline ----------
def run(argv=None):
    ap = argparse.ArgumentParser(description='OneAlpha effects. Example: python oa_fx.py --plan plan.json in.mp4 out.mp4')
    ap.add_argument('files', nargs='*', help='[effect] input output')
    ap.add_argument('--plan'); ap.add_argument('--start', type=float); ap.add_argument('--end', type=float)
    ap.add_argument('--text'); ap.add_argument('--opt', action='append', default=[], help='key=value')
    ap.add_argument('--still', help='seconds, comma-separated: save PNG check frames instead of a video')
    ap.add_argument('--width', type=int, default=1080, help='short side of the output')
    ap.add_argument('--list', action='store_true')
    a = ap.parse_args(argv)
    if a.list:
        for i, (k, fn) in enumerate(sorted(EFFECTS.items())): print(f'{i + 1:2d}. {k:15s} {fn.desc}')
        return
    if a.plan:
        src, dst = a.files[0], a.files[1]; plan = json.load(open(a.plan))
        plan = plan['effects'] if isinstance(plan, dict) else plan
    else:
        name, src, dst = a.files
        d = {'fx': name, 'start': a.start or 0.0, 'end': a.end if a.end is not None else 1e9}
        if a.text: d['text'] = a.text
        for kv in a.opt: k, v = kv.split('=', 1); d[k] = v
        plan = [d]
    for d in plan:
        d['fx'] = ALIASES.get(d['fx'], d['fx'])
        if d['fx'] not in EFFECTS: sys.exit(f"Unknown effect '{d['fx']}'. Try --list.")
    fps, dur, sw, sh = probe(src)
    fps = round(fps, 3)
    for d in plan: d['end'] = min(float(d['end']), dur)
    if sw <= sh: W = a.width; H = int(round(W * sh / sw / 2)) * 2
    else: H = a.width; W = int(round(H * sw / sh / 2)) * 2
    aw = 540 if sw <= sh else int(round(540 * sw / sh / 2)) * 2; ah = int(round(aw * sh / sw / 2)) * 2
    jobs = [Job(d) for d in plan]
    active = lambda t: any(j.start - 0.4 <= t < j.end + 0.4 for j in jobs)

    print(f'Pass 1: finding you in {len(jobs)} effect window(s)...', flush=True)
    trk = Tracker(); masks, faces, thumbs = {}, [], []
    want_thumbs = {int(dur * fps * (k + 0.5) / 10) for k in range(10)}
    for i, fr in enumerate(frames(src, aw, ah, fps)):
        t = i / fps
        if i in want_thumbs: thumbs.append(Image.fromarray(fr.copy()))
        if active(t):
            m, face = trk(fr, int(t * 1000)); masks[i] = m; faces.append(face)
        else:
            faces.append(None); trk.reset()
    track = steady(faces, fps)
    if track is None: track = np.tile([aw / 2, ah * 0.3, aw * 0.18], (max(1, len(faces)), 1))
    for j in jobs:
        if EFFECTS[j.name].uses_cards: j.cards = load_cards(j.o.get('images'), thumbs)

    stills = sorted({int(round(float(s) * fps)) for s in a.still.split(',')}) if a.still else None
    enc = None
    if stills is None:
        os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
        enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-',
                                '-i', src, '-map', '0:v', '-map', '1:a:0?', '-c:v', 'libx264', '-crf', '17', '-preset', 'medium',
                                '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', dst], stdin=subprocess.PIPE)
    print('Pass 2: drawing the effects...', flush=True)
    k = W / aw
    for i, raw in enumerate(frames(src, W, H, fps)):
        t = i / fps
        if stills is not None and i not in stills:
            if i > stills[-1]: break
            continue
        now = [j for j in jobs if j.start <= t < j.end]
        out = raw
        if now:
            f = Frame(); f.W, f.H, f.t, f.fps = W, H, t, fps
            f.img = raw.astype(np.float32) / 255
            m = masks.get(i)
            f.m = cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255 if m is not None else np.zeros((H, W), np.float32)
            cx, cy, cw = track[min(i, len(track) - 1)]
            f.fx, f.fy, f.fw = cx * k, cy * k, max(cw * k, W * 0.06)
            for j in now:
                f.lt = t - j.start
                EFFECTS[j.name](f, j)
            out = (np.clip(f.img, 0, 1) * 255 + 0.5).astype(np.uint8)
        if stills is not None:
            p = dst if len(stills) == 1 else dst.replace('.png', f'_{t:.2f}.png')
            cv2.imwrite(p, cv2.cvtColor(out, cv2.COLOR_RGB2BGR)); print('saved', p)
        else:
            enc.stdin.write(out.tobytes())
            if i % int(fps * 5) == 0: print(f'  {t:5.1f}s / {dur:.1f}s', flush=True)
    trk.seg.close(); trk.det.close()
    if enc:
        enc.stdin.close(); enc.wait(); print('Done:', dst)
