"""Measures the 24 lighting looks from a reference reel into lighting24.npz.

For each look: how much brighter/darker and which colour every part of the wall and the person became,
compared with the same room in its plain light. Stored as small light maps placed relative to the face.

    .venv/bin/python looks/build_lighting.py reference.mp4
"""
import os, sys, subprocess
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine import Tracker

# (name, start, end) in the reference; the plain room is BASE.
LOOKS = [('spotlight', .35, .77), ('backlight', .77, 1.67), ('rim-light', 1.67, 2.57), ('rembrandt', 2.57, 3.27),
         ('butterfly', 3.27, 4.03), ('moonlight', 4.03, 5.07), ('flashlight', 5.07, 5.8), ('screen-light', 5.8, 6.77),
         ('hard-light', 6.77, 7.7), ('soft-light', 7.7, 8.57), ('golden-hour', 8.57, 9.47), ('blue-hour', 9.47, 10.37),
         ('neon', 10.37, 11.2), ('projector', 11.2, 11.97), ('top-light', 11.97, 13.07), ('side-light', 13.07, 14.0),
         ('fluorescent', 14.0, 14.9), ('incandescent', 14.9, 15.8), ('under-light', 15.8, 16.5), ('low-key', 16.5, 17.33),
         ('high-key', 17.33, 18.07), ('filtered', 18.07, 19.0), ('noir', 19.0, 19.73), ('silhouette', 19.73, 20.67)]
BASE = (20.9, 27.6)
W, H = 480, 848; GW, GH = 60, 106          # light-map size
EPS = 0.035


def grab(src, t):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', src, '-frames:v', '1', '-vf', f'scale={W}:{H}',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(H, W, 3)


def track(trk, rgb, k):
    trk.reset(); m = f = None
    for i in range(3): m, f = trk(rgb, k * 100 + i)   # settle the temporal smoothing
    return m.astype(np.float32) / 255, f


def small(a): return cv2.resize(a, (GW, GH), interpolation=cv2.INTER_AREA)


def fill(val, wt, sigma):
    """Normalized convolution: a smooth map from values known only where wt > 0."""
    num = cv2.GaussianBlur(val * wt[..., None], (0, 0), sigma); den = cv2.GaussianBlur(wt, (0, 0), sigma)[..., None]
    out = num / np.maximum(den, 1e-4)
    far = den < 0.02                          # nothing known nearby: use the overall average
    if far.any():
        avg = (val * wt[..., None]).sum((0, 1)) / max(wt.sum(), 1e-4)
        out = np.where(far, avg, out)
    return out


def main(src):
    trk = Tracker(); k = 0
    bases = []
    for t in np.linspace(BASE[0], BASE[1], 9):
        rgb = grab(src, t); m, f = track(trk, rgb, k); k += 1; bases.append((rgb.astype(np.float32) / 255, m, f))
    base = np.median([b[0] for b in bases], 0); bm = np.median([b[1] for b in bases], 0)
    face = np.median([b[2] for b in bases if b[2]], 0)
    cap = np.zeros((H, W), np.float32); cap[int(H * .49):int(H * .6), int(W * .2):int(W * .8)] = 1   # its captions
    out = {'names': np.array([n for n, *_ in LOOKS]), 'face': np.float32(face), 'size': np.float32([W, H])}
    for name, a, b in LOOKS:
        bg_r, p_r, bg_w, p_w = 0, 0, 0, 0
        for t in np.linspace(a + (b - a) * 0.25, b - (b - a) * 0.2, 3):
            u8 = grab(src, t); m, _ = track(trk, u8, k); k += 1; rgb = u8.astype(np.float32) / 255
            ratio = np.clip((rgb + EPS) / (base + EPS), 0, 8)
            wall = np.clip(1 - np.maximum(m, bm) * 1.6, 0, 1)
            pers = np.clip(np.minimum(m, bm) * 1.6 - 0.6, 0, 1) * (1 - cap)
            wall_s, pers_s = small(wall), small(pers)
            bg_r = bg_r + small(ratio * wall[..., None]); bg_w = bg_w + wall_s
            p_r = p_r + small(ratio * pers[..., None]); p_w = p_w + pers_s
        bgv = bg_r / np.maximum(bg_w, 1e-4)[..., None]; pv = p_r / np.maximum(p_w, 1e-4)[..., None]
        out['bg_' + name] = fill(bgv, (bg_w > 0.3).astype(np.float32) * bg_w, 1.6).astype(np.float16)
        out['p_' + name] = fill(pv, (p_w > 0.3).astype(np.float32) * p_w, 3.0).astype(np.float16)
        print(name, 'wall', out['bg_' + name].reshape(-1, 3).mean(0).round(2), 'person', out['p_' + name].reshape(-1, 3).mean(0).round(2), flush=True)
    trk.seg.close(); trk.det.close()
    dst = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lighting24.npz')
    np.savez_compressed(dst, **out); print('saved', dst, os.path.getsize(dst) // 1024, 'KB')


if __name__ == '__main__':
    main(sys.argv[1])
