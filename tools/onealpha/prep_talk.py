#!/usr/bin/env python3
"""prep_talk.py: raw talking-head clip -> edit-ready OneAlpha plate.

  1. detect silences with ffmpeg silencedetect; every pause longer than --max-gap (0.1 s) is cut,
     keeping --handle (0.04 s) of room tone on each side so words never clip
  2. crop to 9:16 around the speaker's face (OpenCV), scale 1080x1920, 30 fps, -14 LUFS
  3. transcribe the cut plate with local Whisper (word timestamps) -> Remotion Caption[] JSON
  4. optional: person matte (ghost-editor BiRefNet, CPU) for the hook seconds, so hook text can
     sit BEHIND the speaker

Outputs go to public/projects/<name>/: talk.mp4, captions.json, cuts.json, talk-matte.webm.

Usage:
  python3 tools/onealpha/prep_talk.py public/footage/raw/clip.mp4 --name first-video [--matte-seconds 3]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GHOST = Path.home() / ".claude/skills/ghost-editor/scripts"
MATTE_PY = Path(os.environ.get("MATTE_VENV", Path.home() / ".venvs/ghost-matte")) / "bin/python"


def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, check=True, text=True, capture_output=True, **kw)


def probe(src: Path) -> dict:
    out = run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height", "-show_entries",
               "format=duration", "-of", "json", str(src)]).stdout
    j = json.loads(out)
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    return {"w": v["width"], "h": v["height"], "dur": float(j["format"]["duration"])}


def silences(src: Path, noise_db: float, min_gap: float) -> list[tuple[float, float]]:
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", str(src), "-vn", "-af",
                          f"silencedetect=noise={noise_db}dB:d={min_gap}", "-f", "null", "-"],
                         text=True, capture_output=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    return list(zip(starts, ends + [1e9] * (len(starts) - len(ends))))


def keep_segments(dur: float, sil: list[tuple[float, float]], max_gap: float, handle: float) -> list[tuple[float, float]]:
    """speech segments = complement of silences; a silence longer than max_gap is cut down to 2*handle"""
    keep, cur = [], 0.0
    for s, e in sil:
        s, e = max(0.0, s), min(dur, e)
        if e - s <= max_gap:
            continue
        a, b = s + handle, e - handle
        if s <= 0.01:  # leading silence: drop entirely (keep one handle before speech)
            cur = max(0.0, e - handle)
            continue
        if e >= dur - 0.01:  # trailing silence
            keep.append((cur, min(dur, s + handle)))
            cur = dur
            break
        keep.append((cur, a))
        cur = b
    if cur < dur - 0.01:
        keep.append((cur, dur))
    return [(round(a, 3), round(b, 3)) for a, b in keep if b - a > 0.05]


def face_center_x(src: Path, w: int, dur: float) -> float:
    """median horizontal face centre (0..1) over ~12 sampled frames; 0.5 when no face found"""
    try:
        import cv2  # noqa: PLC0415
    except ImportError:
        return 0.5
    if not hasattr(cv2, "CascadeClassifier"):  # OpenCV 5 removed the Haar detector
        return 0.5
    cas = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    cap = cv2.VideoCapture(str(src))
    xs = []
    for i in range(12):
        cap.set(cv2.CAP_PROP_POS_MSEC, (i + 0.5) / 12 * dur * 1000)
        ok, frame = cap.read()
        if not ok:
            continue
        g = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = cas.detectMultiScale(g, 1.1, 5, minSize=(g.shape[0] // 10, g.shape[0] // 10))
        if len(faces):
            x, y, fw, fh = max(faces, key=lambda f: f[2] * f[3])
            xs.append((x + fw / 2) / w)
    cap.release()
    return sorted(xs)[len(xs) // 2] if xs else 0.5


def render_plate(src: Path, segs, out: Path, info: dict, cx: float) -> None:
    W, H = 1080, 1920
    # crop the widest 9:16 window centred on the face (clamped to the frame)
    ch = info["h"]
    cw = min(info["w"], round(ch * 9 / 16 / 2) * 2)
    x0 = int(min(max(cx * info["w"] - cw / 2, 0), info["w"] - cw))
    parts, labels = [], []
    for i, (a, b) in enumerate(segs):
        fade = min(0.012, (b - a) / 4)
        parts.append(f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS[v{i}];"
                     f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d={fade},afade=t=out:st={b - a - fade}:d={fade}[a{i}];")
        labels.append(f"[v{i}][a{i}]")
    graph = "".join(parts) + "".join(labels) + f"concat=n={len(segs)}:v=1:a=1[cv][ca];" \
        f"[cv]crop={cw}:{ch}:{x0}:0,scale={W}:{H}:flags=lanczos,fps=30,setsar=1,format=yuv420p[ov];" \
        f"[ca]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[oa]"
    run(["ffmpeg", "-hide_banner", "-nostdin", "-y", "-i", str(src), "-filter_complex", graph, "-map", "[ov]",
         "-map", "[oa]", "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-c:a", "aac", "-b:a", "192k",
         "-movflags", "+faststart", str(out)])


def transcribe(plate: Path, model: str, language: str | None) -> list[dict]:
    import whisper  # openai-whisper, local  # noqa: PLC0415
    m = whisper.load_model(model)
    res = m.transcribe(str(plate), word_timestamps=True, language=language, fp16=False,
                       initial_prompt="Um, uh, so, like, you know.")
    caps = []
    for seg in res["segments"]:
        for wd in seg.get("words", []):
            text = wd["word"]
            caps.append({"text": text if text.startswith(" ") or not caps else " " + text.lstrip(),
                         "startMs": round(wd["start"] * 1000), "endMs": round(wd["end"] * 1000),
                         "timestampMs": round((wd["start"] + wd["end"]) / 2 * 1000), "confidence": wd.get("probability")})
    if caps:
        caps[0]["text"] = caps[0]["text"].lstrip()
    return caps


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("--name", required=True, help="project name -> public/projects/<name>/")
    ap.add_argument("--max-gap", type=float, default=0.1, help="cut every pause longer than this (s)")
    ap.add_argument("--handle", type=float, default=0.04, help="room tone kept each side of a cut (s)")
    ap.add_argument("--noise-db", type=float, default=-35, help="silence threshold (dBFS)")
    ap.add_argument("--whisper-model", default=os.environ.get("ONEALPHA_WHISPER_MODEL", "small"))
    ap.add_argument("--language", default="en")
    ap.add_argument("--matte-seconds", type=float, default=0, help="matte the first N s of the cut plate (hook behind speaker)")
    ap.add_argument("--matte-ranges", help="or explicit plate ranges, e.g. 0-3.2,10.5-12")
    a = ap.parse_args()

    src = Path(a.src).resolve()
    out_dir = ROOT / "public/projects" / a.name
    out_dir.mkdir(parents=True, exist_ok=True)
    info = probe(src)

    sil = silences(src, a.noise_db, a.max_gap)
    segs = keep_segments(info["dur"], sil, a.max_gap, a.handle)
    kept = sum(b - x for x, b in segs)
    cx = face_center_x(src, info["w"], info["dur"])
    plate = out_dir / "talk.mp4"
    render_plate(src, segs, plate, info, cx)
    print(f"cut: {info['dur']:.2f}s -> {kept:.2f}s ({len(segs)} segments, {len(segs) - 1} cuts), face x={cx:.2f}")

    caps = transcribe(plate, a.whisper_model, a.language)
    (out_dir / "captions.json").write_text(json.dumps(caps, indent=1))
    print(f"captions: {len(caps)} words")

    (out_dir / "cuts.json").write_text(json.dumps({"source": str(src), "source_duration": info["dur"],
                                                   "plate_duration": round(kept, 3), "kept_source_ranges": segs,
                                                   "max_gap": a.max_gap, "handle": a.handle}, indent=1))

    ranges = a.matte_ranges or (f"0-{a.matte_seconds}" if a.matte_seconds else None)
    if ranges:
        if not MATTE_PY.exists():
            sys.exit(f"no matte venv at {MATTE_PY}: run bash ~/.claude/skills/ghost-editor/scripts/setup_matte.sh")
        run([str(MATTE_PY), str(GHOST / "matte.py"), str(plate), "-o", str(out_dir / "talk-matte.webm"),
             "--ranges", ranges, "--backend", "ort", "--provider", "cpu"])
        print(f"matte: {ranges} -> talk-matte.webm")
    print(f"done: {out_dir.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
