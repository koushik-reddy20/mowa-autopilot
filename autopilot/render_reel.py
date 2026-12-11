#!/usr/bin/env python3
"""Render one silent 9:16 reel from a plan.json (runs in the cloud or on Windows).

The reel is silent on purpose: the trending song is added from Instagram's own
music library at posting time, so the reel joins the song's audio page legally.
Cuts are timed to the song's BPM so they land on the beat once the song is added.

Usage:
  python autopilot/render_reel.py reels/2026-12-12/plan.json [--media-dir DIR]

Visual sources, tried in this order per shot (AI first, then stock):
  1. AI image   (REPLICATE_API_TOKEN -> FLUX schnell, or OPENAI_API_KEY)
  2. Stock video (PIXABAY_API_KEY free, or PEXELS_API_KEY)
  3. Local files (--media-dir), mainly for testing on the laptop
"""
import argparse, json, os, random, re, shutil, subprocess, sys, time
import urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "assets" / "fonts"
WATERMARK = ROOT / "assets" / "watermark.png"
W, H, FPS = 1080, 1920, 30
UA = {"User-Agent": "mowa-autopilot/1.0"}

GRADES = {
    "warm": "eq=contrast=1.05:saturation=1.08:gamma=1.02,colorbalance=rs=0.05:bs=-0.05:rm=0.04:bm=-0.03",
    "cool": "eq=contrast=1.06:saturation=0.92,colorbalance=rs=-0.04:bs=0.06:rm=-0.02:bm=0.05",
    "moody": "eq=contrast=1.12:saturation=0.82:gamma=0.95,colorbalance=bs=0.04:rh=0.03",
    "clarity": "cas=0.45,eq=contrast=1.05:saturation=1.06:gamma=1.03",
    "none": "null",
}
VIDEO_EXT = {".mp4", ".mov", ".m4v", ".webm", ".mkv"}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp"}


def log(*a):
    print("[render]", *a, flush=True)


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        sys.stderr.write(r.stderr[-3000:])
        raise RuntimeError("ffmpeg failed: " + " ".join(map(str, cmd[:6])))
    return r


def fpath(p):
    """Path for use inside an ffmpeg filter string (Windows drive colon escaped)."""
    s = Path(p).resolve().as_posix()
    return s.replace(":", "\\:")


def http_get(url, headers=None, timeout=120):
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def download(url, dest, headers=None):
    dest.write_bytes(http_get(url, headers, timeout=300))
    return dest


# ---------------------------------------------------------------- media sources
def ai_image(prompt, dest):
    full = prompt + ", vertical 9:16, cinematic, no text, no watermark, no logo"
    tok = os.environ.get("REPLICATE_API_TOKEN")
    if tok:
        body = json.dumps({"input": {"prompt": full, "aspect_ratio": "9:16",
                                      "output_format": "jpg", "output_quality": 95}}).encode()
        req = urllib.request.Request(
            "https://api.replicate.com/v1/models/black-forest-labs/flux-schnell/predictions",
            data=body, headers={**UA, "Authorization": f"Bearer {tok}",
                                "Content-Type": "application/json", "Prefer": "wait"})
        with urllib.request.urlopen(req, timeout=180) as r:
            out = json.load(r)
        for _ in range(30):
            if out.get("status") == "succeeded":
                break
            if out.get("status") in ("failed", "canceled"):
                raise RuntimeError(out.get("error"))
            time.sleep(3)
            out = json.loads(http_get(out["urls"]["get"], {"Authorization": f"Bearer {tok}"}))
        url = out["output"][0] if isinstance(out["output"], list) else out["output"]
        return download(url, dest.with_suffix(".jpg"))
    key = os.environ.get("OPENAI_API_KEY")
    if key:
        import base64
        model = os.environ.get("OPENAI_IMAGE_MODEL", "gpt-image-1")
        body = json.dumps({"model": model, "prompt": full, "size": "1024x1536", "n": 1,
                           "quality": os.environ.get("OPENAI_IMAGE_QUALITY", "medium")}).encode()
        req = urllib.request.Request("https://api.openai.com/v1/images/generations", data=body,
                                     headers={**UA, "Authorization": f"Bearer {key}",
                                              "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=300) as r:
            data = json.load(r)["data"][0]
        p = dest.with_suffix(".png")
        if data.get("b64_json"):
            p.write_bytes(base64.b64decode(data["b64_json"]))
            return p
        return download(data["url"], p)
    return None


def pexels_video(query, min_dur, dest, used):
    key = os.environ.get("PEXELS_API_KEY")
    if not key:
        return None
    q = urllib.parse.urlencode({"query": query, "orientation": "portrait", "per_page": 20})
    res = json.loads(http_get(f"https://api.pexels.com/videos/search?{q}", {"Authorization": key}))
    vids = [v for v in res.get("videos", []) if v["duration"] >= min_dur and v["id"] not in used]
    if not vids:
        return None
    v = random.choice(vids[:8])
    files = [f for f in v["video_files"] if f.get("file_type") == "video/mp4" and f.get("height")]
    files.sort(key=lambda f: abs(f["height"] - 1920) + (5000 if f["height"] < 1280 else 0))
    used.add(v["id"])
    return download(files[0]["link"], dest.with_suffix(".mp4"))


def pixabay_video(query, min_dur, dest, used):
    key = os.environ.get("PIXABAY_API_KEY")
    if not key:
        return None
    q = urllib.parse.urlencode({"key": key, "q": query[:100], "per_page": 30, "safesearch": "true"})
    res = json.loads(http_get(f"https://pixabay.com/api/videos/?{q}"))
    hits = [h for h in res.get("hits", []) if h.get("duration", 0) >= min_dur and h["id"] not in used]
    if not hits:
        return None
    # prefer vertical clips, then the rest (landscape gets centre-cropped to 9:16)
    hits.sort(key=lambda h: 0 if h["videos"]["large"].get("height", 0) > h["videos"]["large"].get("width", 1) else 1)
    h = random.choice(hits[:6])
    v = next((h["videos"][k] for k in ("large", "medium") if h["videos"].get(k, {}).get("url")), None)
    if not v:
        return None
    used.add(h["id"])
    return download(v["url"], dest.with_suffix(".mp4"))


def stock_video(query, min_dur, dest, used):
    return pixabay_video(query, min_dur, dest, used) or pexels_video(query, min_dur, dest, used)


def local_media(media_dir, used, query=""):
    """Pick a file from a folder; files whose names share words with the query win."""
    d = Path(media_dir)
    if not d.is_dir():
        return None
    pool = [p for p in d.rglob("*") if p.suffix.lower() in VIDEO_EXT | IMAGE_EXT and p not in used]
    if not pool:
        return None
    words = set(re.findall(r"[a-z]+", (query or "").lower()))
    score = lambda p: len(words & set(re.findall(r"[a-z]+", p.as_posix().lower())))
    best = max(map(score, pool))
    p = random.choice([x for x in pool if score(x) == best])
    used.add(p)
    return p


LIBRARY = ROOT / "library"  # the owner's own picked footage/images (see library/README.md)


def get_media(shot, i, dur, work, media_dir, used_pexels, used_local):
    dest = work / f"src_{i:02d}"
    order = {"library": ["library", "ai", "stock"], "stock": ["stock", "ai", "library"]}.get(
        shot.get("source", "auto"), ["ai", "stock", "library"])
    order.append("local")
    for src in order:
        try:
            if src == "ai" and shot.get("prompt"):
                p = ai_image(shot["prompt"], dest)
            elif src == "stock" and shot.get("query"):
                p = stock_video(shot["query"], dur, dest, used_pexels)
            elif src == "library":
                p = local_media(LIBRARY, used_local, shot.get("query", ""))
            elif src == "local" and media_dir:
                p = local_media(media_dir, used_local, shot.get("query", ""))
            else:
                p = None
            if p:
                log(f"shot {i}: {src} -> {Path(p).name}")
                return Path(p)
        except Exception as e:  # try the next source
            log(f"shot {i}: {src} failed: {e}")
    raise RuntimeError(f"no media for shot {i} (set REPLICATE_API_TOKEN / PEXELS_API_KEY or --media-dir)")


def probe_duration(p):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)])
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


# ---------------------------------------------------------------- text helpers
def clean_text(t):
    t = re.sub(r"[\U00010000-\U0010FFFF☀-➿️]", "", t or "")  # drawtext can't draw emoji
    return t.strip()


def wrap(t, width):
    out = []
    for para in t.split("\n"):
        line = ""
        for w in para.split():
            if line and len(line) + 1 + len(w) > width:
                out.append(line)
                line = w
            else:
                line = (line + " " + w).strip()
        out.append(line)
    return "\n".join(out)


def drawtext(textfile, font, size, start, end, y="(h-text_h)/2", box=False):
    fade = 0.35
    alpha = (f"if(lt(t,{start}),0,if(lt(t,{start + fade}),(t-{start})/{fade},"
             f"if(lt(t,{end - fade}),1,if(lt(t,{end}),({end}-t)/{fade},0))))")
    return (f"drawtext=fontfile='{fpath(font)}':textfile='{fpath(textfile)}':fontsize={size}:"
            f"fontcolor=white:line_spacing={int(size * 0.3)}:x=(w-text_w)/2:y={y}:"
            f"shadowcolor=black@0.55:shadowx=0:shadowy=4:alpha='{alpha}'"
            + (f":box=1:boxcolor=black@0.45:boxborderw={int(size * 0.45)}" if box else ""))


# ---------------------------------------------------------------- rendering
def render_segment(src, dur, out, st, grade, flash, text=None, img_zoom=True):
    n = max(1, round(dur * FPS))
    z = st["zoom"]
    vf = []
    is_img = src.suffix.lower() in IMAGE_EXT
    if is_img:
        inputs = ["-i", str(src)]
        vf.append(f"scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,crop={W * 2}:{H * 2}")
        vf.append(f"zoompan=z='1+{z}*on/{n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s={W}x{H}:fps={FPS}")
    else:
        sd = probe_duration(src)
        ss = max(0.0, random.uniform(0, max(0.0, sd - dur - 0.2))) if sd > dur + 0.5 else 0
        inputs = ["-ss", f"{ss:.2f}", "-i", str(src)]
        vf.append(f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1")
        vf.append(f"scale=w='trunc({W}*(1+{z}*t/{dur:.3f})/2)*2':h=-2:eval=frame,crop={W}:{H}")
        if sd and sd < dur:
            vf.append(f"tpad=stop_mode=clone:stop_duration={dur - sd + 0.1:.2f}")
    vf.append(GRADES.get(grade, "null"))
    if st.get("vignette"):
        vf.append("vignette=PI/5")
    if flash:
        vf.append(f"fade=t=in:st=0:d={flash}:color=white")
    if text:
        vf.append(text)
    vf.append("format=yuv420p")
    run(["ffmpeg", "-v", "error", "-y", *inputs, "-vf", ",".join(vf), "-frames:v", str(n),
         "-r", str(FPS), "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "17", str(out)])
    return n / FPS


def render(plan_path, media_dir=None):
    plan_path = Path(plan_path).resolve()
    day = plan_path.parent
    plan = json.loads(plan_path.read_text(encoding="utf-8-sig"))
    styles = json.loads((ROOT / "autopilot" / "styles.json").read_text(encoding="utf-8-sig"))
    st = {**styles[plan.get("style", "cinematic_slow")], **plan.get("style_overrides", {})}
    grade = plan.get("grade", st["grade"])
    font = FONTS / st["font"]
    bpm = float(plan["song"].get("bpm") or 90)
    beat = 60.0 / bpm
    random.seed(plan.get("seed", day.name))

    work = day / "work"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    segs, t, cuts = [], 0.0, []
    used_p, used_l = set(), set()

    hook = clean_text(plan.get("hook", ""))
    wrap_w = 16 if st["font_size"] >= 90 else 20
    hook_file = work / "hook.txt"
    hook_file.write_text(wrap(hook, wrap_w), encoding="utf-8")

    # 1. optional black hook screen (snapped to whole beats)
    if st.get("intro_black"):
        d = max(1, round(st["intro_black"] / beat)) * beat
        out = work / "seg_00.mp4"
        txt = drawtext(hook_file, font, st["font_size"], 0.25, d + 0.05)
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=black:s={W}x{H}:r={FPS}",
             "-vf", txt + ",format=yuv420p", "-frames:v", str(round(d * FPS)), "-c:v", "libx264",
             "-crf", "17", str(out)])
        segs.append(out)
        t += d

    # 2. shots, each a whole number of beats long
    lines = plan.get("lines", [])
    for i, shot in enumerate(plan["shots"], 1):
        d = max(1, int(shot.get("beats", 4))) * beat
        src = get_media(shot, i, d, work, media_dir, used_p, used_l)
        text = None
        if st["hook_on"] == "per_shot" and i - 1 < len(lines) and clean_text(lines[i - 1]):
            tf = work / f"line_{i:02d}.txt"
            tf.write_text(wrap(clean_text(lines[i - 1]), wrap_w), encoding="utf-8")
            text = drawtext(tf, font, st["font_size"], 0.15, d + 0.05, box=True)
        elif st["hook_on"] == "first_shot" and i == 1 and hook:
            text = drawtext(hook_file, font, st["font_size"], 0.2, min(d, st.get("hook_seconds", 3)), "h*0.30", box=True)
        flash = st["flash"] if (i > 1 or st.get("intro_black")) else 0
        out = work / f"seg_{i:02d}.mp4"
        cuts.append(round(t, 3))
        t += render_segment(src, d, out, st, grade, flash, text)
        segs.append(out)

    # 3. join + watermark + fade out + silent audio track
    lst = work / "list.txt"
    lst.write_text("".join(f"file '{s.as_posix()}'\n" for s in segs), encoding="utf-8")
    joined = work / "joined.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(joined)])
    total = probe_duration(joined)
    final = day / "reel.mp4"
    wm_w = int(plan.get("watermark_width", 230))
    fc = (f"[1:v]scale={wm_w}:-1,format=rgba,colorchannelmixer=aa=0.55[wm];"
          f"[0:v][wm]overlay=W-w-48:H-h-170,fade=t=out:st={total - 0.45:.2f}:d=0.45,format=yuv420p[v]")
    run(["ffmpeg", "-v", "error", "-y", "-i", str(joined), "-i", str(WATERMARK),
         "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
         "-filter_complex", fc, "-map", "[v]", "-map", "2:a", "-shortest",
         "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-maxrate", "9M", "-bufsize", "18M",
         "-profile:v", "high", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(final)])

    # 4. cover, contact sheet for the quality check, caption
    cover_t = min(total - 0.1, (cuts[0] + 0.6) if st.get("intro_black") else 1.0)
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{cover_t:.2f}", "-i", str(final), "-frames:v", "1",
         "-vf", "scale=540:-1", "-q:v", "3", str(day / "cover.jpg")])
    run(["ffmpeg", "-v", "error", "-y", "-i", str(final), "-vf",
         f"fps=1.5,scale=180:-1,tile=8x{max(1, int(total * 1.5 / 8 + 0.99))}", "-frames:v", "1",
         str(day / "sheet.jpg")])
    (day / "caption.txt").write_text(plan.get("caption", ""), encoding="utf-8")
    info = {
        "date": plan.get("date", day.name), "song": plan["song"], "style": plan.get("style"),
        "hook": plan.get("hook", ""), "caption": plan.get("caption", ""),
        "post_time": plan.get("post_time", "20:00"), "duration": round(total, 2),
        "cuts": cuts, "why": plan.get("why", ""),
    }
    (day / "info.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    if not os.environ.get("KEEP_WORK"):
        shutil.rmtree(work, ignore_errors=True)
    log(f"done: {final} ({total:.1f}s, {final.stat().st_size / 1e6:.1f} MB)")
    return final


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--media-dir")
    a = ap.parse_args()
    render(a.plan, a.media_dir)
