"""
Podcast Video Maker
-------------------
Turn an audio episode into a YouTube-ready video (1920x1080) with your logo,
episode number, category and title, plus a waveform that moves with your voice.
It also saves a matching thumbnail image.

Image only:
    python podcast_video_maker.py --ep 1 --category "History" --title "Every Journey Has a Beginning"

Image + video:
    python podcast_video_maker.py --ep 1 --category "History" --title "Every Journey Has a Beginning" --audio episode1.mp3

Branding (logo, show name, colours) lives in config.json.
Requires Python 3.8+ and Pillow. The video step also needs FFmpeg 4.4 or newer.
"""
import argparse, glob, json, os, random, re, shutil, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1920, 1080
COL_X, COL_W = 930, 860                    # right-hand text column
WAVE_BOX = (930, 860, 1790, 960)           # where the waveform plays (x1, y1, x2, y2)

DEFAULTS = {
    "show_name": "Your Podcast",
    "show_name_under_logo": True,
    "logo": "assets/logo_placeholder.png",
    "logo_remove_white_background": False,
    "episode_label": "EPISODE",
    "number_digits": 3,
    "decorations": True,
    "colors": {
        "title": "#14284B",
        "episode": "#1B4F8F",
        "accent": "#F2A91E",
        "pill_text": "#14284B",
        "show_name": "#14284B",
        "background_center": "#FFFFFF",
        "background_edge": "#E3EDF8",
        "decor_1": "#1B4F8F",
        "decor_2": "#F2A91E",
        "waveform": "#F2A91E",
    },
}


# ---------------------------------------------------------------- helpers
def rel(path):
    return path if os.path.isabs(path) else os.path.join(HERE, path)


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def load_config(path):
    cfg = json.loads(json.dumps(DEFAULTS))
    if path and os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            user = json.load(f)
        colors = user.pop("colors", {})
        cfg.update(user)
        cfg["colors"].update(colors)
    elif path:
        sys.exit(f"Config file not found: {path}")
    return cfg


def font(name, size):
    return ImageFont.truetype(rel(os.path.join("assets", "fonts", f"Poppins-{name}.ttf")), size)


def remove_white(img):
    """Make a white background transparent (for logos saved on white)."""
    img = img.convert("RGBA")
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = px[x, y]
            m = min(r, g, b)
            alpha = max(0, min(255, (250 - m) * 9)) * a // 255
            if alpha < 255:
                k = max(alpha / 255, 1e-3)
                r = int(max(0, min(255, (r - 255 * (1 - k)) / k)))
                g = int(max(0, min(255, (g - 255 * (1 - k)) / k)))
                b = int(max(0, min(255, (b - 255 * (1 - k)) / k)))
            px[x, y] = (r, g, b, alpha)
    return img


def trim(img):
    box = img.getchannel("A").point(lambda v: 255 if v > 10 else 0).getbbox()
    return img.crop(box) if box else img


def wrap(draw, text, fnt, max_w):
    lines, cur = [], ""
    for w in text.split():
        test = (cur + " " + w).strip()
        if draw.textlength(test, font=fnt) <= max_w:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def fit_title(draw, title, max_w, max_lines=4):
    for size in range(96, 50, -2):
        f = font("Bold", size)
        lines = wrap(draw, title, f, max_w)
        if len(lines) <= max_lines and all(draw.textlength(l, font=f) <= max_w for l in lines):
            return f, lines
    f = font("Bold", 52)
    return f, wrap(draw, title, f, max_w)[:max_lines]


# ---------------------------------------------------------------- drawing
def background(cfg):
    c = cfg["colors"]
    inner, outer = hex_rgb(c["background_center"]), hex_rgb(c["background_edge"])
    # soft radial gradient, centred slightly left (behind the logo); built small, then smoothed up
    sw, sh = 192, 108
    cx, cy, rad = sw * 0.32, sh * 0.48, sw * 0.85
    small = Image.new("L", (sw, sh))
    small.putdata([min(255, int(255 * (((x - cx) ** 2 + (y - cy) ** 2) ** 0.5) / rad))
                   for y in range(sh) for x in range(sw)])
    mask = small.resize((W, H), Image.BICUBIC)
    img = Image.composite(Image.new("RGB", (W, H), outer), Image.new("RGB", (W, H), inner), mask).convert("RGBA")
    if cfg["decorations"]:
        s = 2
        layer = Image.new("RGBA", (W * s, H * s), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        d1, d2 = hex_rgb(c["decor_1"]), hex_rgb(c["decor_2"])
        for (rx, ry, col, op, rot) in [(900, 360, d1, 20, -8), (980, 470, d2, 34, 6)]:
            e = Image.new("RGBA", (rx * 2 * s + 20, ry * 2 * s + 20), (0, 0, 0, 0))
            ImageDraw.Draw(e).ellipse([10, 10, rx * 2 * s + 10, ry * 2 * s + 10], outline=col + (op,), width=5)
            e = e.rotate(rot, expand=True, resample=Image.BICUBIC)
            layer.alpha_composite(e, (W * s // 2 - e.width // 2, H * s // 2 - e.height // 2))
        rnd = random.Random(11)
        for _ in range(140):
            x, y = rnd.uniform(0, W * s), rnd.uniform(0, H * s)
            r = rnd.choice([3.2, 4.4, 6]); col = rnd.choice([d1, d2]); op = int(rnd.uniform(0.12, 0.4) * 255)
            d.ellipse([x - r, y - r, x + r, y + r], fill=col + (op,))
        img.alpha_composite(layer.resize((W, H), Image.LANCZOS))
    return img


def make_image(cfg, ep, category, title, out_png, for_video=False):
    c = cfg["colors"]
    img = background(cfg)

    # ---- left: logo (+ optional show name under it)
    logo = Image.open(rel(cfg["logo"]))
    logo = remove_white(logo) if cfg["logo_remove_white_background"] else logo.convert("RGBA")
    logo = trim(logo)
    show = cfg.get("show_name") if cfg.get("show_name_under_logo") else ""
    name_font = font("Bold", 76)
    name_h = 100 if show else 0
    box_w, box_h = 640, 760 - name_h
    s = min(box_w / logo.width, box_h / logo.height)
    logo = logo.resize((max(1, round(logo.width * s)), max(1, round(logo.height * s))), Image.LANCZOS)
    left_cx = 470
    top = (H - (logo.height + name_h)) // 2
    img.alpha_composite(logo, (left_cx - logo.width // 2, top))
    d = ImageDraw.Draw(img)
    if show:
        nf = name_font
        while d.textlength(show, font=nf) > box_w and nf.size > 36:
            nf = font("Bold", nf.size - 4)
        d.text((left_cx, top + logo.height + 20), show, font=nf, fill=hex_rgb(c["show_name"]), anchor="mt")

    # ---- right: category pill, episode number, title
    cat_font, ep_font = font("Medium", 30), font("Medium", 40)
    spaced = " ".join(category.upper()) if category else ""
    cat_w = d.textlength(spaced, font=cat_font) if spaced else 0
    pill_h, pad = 62, 34
    title_font, lines = fit_title(d, title, COL_W)
    line_h = round(title_font.size * 1.18)
    content_h = (pill_h + 34 if spaced else 0) + 56 + 26 + line_h * len(lines) + 48
    area_top, area_bot = 110, (WAVE_BOX[1] - 30 if for_video else H - 110)
    y = area_top + max(0, (area_bot - area_top - content_h) // 2)

    shapes = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shapes)
    accent = hex_rgb(c["accent"])
    if spaced:
        sd.rounded_rectangle([COL_X * 2, y * 2, (COL_X + cat_w + pad * 2) * 2, (y + pill_h) * 2],
                             radius=pill_h, fill=accent + (255,))
        pill_y = y
        y += pill_h + 34
    ep_y = y
    y += 56 + 26
    title_y = y
    y += line_h * len(lines) + 40
    sd.rounded_rectangle([COL_X * 2, y * 2, (COL_X + 170) * 2, (y + 8) * 2], radius=8, fill=accent + (255,))
    if for_video:
        x1, y1, x2, y2 = WAVE_BOX
        sd.rounded_rectangle([x1 * 2, y1 * 2, x2 * 2, y2 * 2], radius=50, fill=hex_rgb(c["episode"]) + (22,))
    img.alpha_composite(shapes.resize((W, H), Image.LANCZOS))

    d = ImageDraw.Draw(img)
    if spaced:
        d.text((COL_X + pad, pill_y + pill_h / 2), spaced, font=cat_font, fill=hex_rgb(c["pill_text"]), anchor="lm")
    num = str(ep).zfill(int(cfg["number_digits"]))
    d.text((COL_X, ep_y), f"{cfg['episode_label']} {num}".strip(), font=ep_font, fill=hex_rgb(c["episode"]))
    for i, line in enumerate(lines):
        d.text((COL_X, title_y + i * line_h), line, font=title_font, fill=hex_rgb(c["title"]))

    img.convert("RGB").save(out_png)
    return out_png


# ---------------------------------------------------------------- ffmpeg
def _supports_waveform(exe):
    try:
        out = subprocess.run([exe, "-hide_banner", "-h", "filter=showwaves"],
                             capture_output=True, text=True, timeout=20).stdout
        return "cline" in out and "colors" in out
    except Exception:
        return False


def find_ffmpeg(user_path=None):
    """Prefer --ffmpeg, then a winget install on Windows, then PATH. Skips builds that are too old."""
    cands = [user_path] if user_path else []
    la = os.environ.get("LOCALAPPDATA", "")
    if la:
        cands.append(os.path.join(la, "Microsoft", "WinGet", "Links", "ffmpeg.exe"))
        cands += sorted(glob.glob(os.path.join(la, "Microsoft", "WinGet", "Packages",
                                               "Gyan.FFmpeg*", "**", "bin", "ffmpeg.exe"), recursive=True), reverse=True)
    cands += [r"C:\ffmpeg\bin\ffmpeg.exe", "/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg", "/usr/bin/ffmpeg"]
    w = shutil.which("ffmpeg")
    if w:
        cands.append(w)
    seen, old = set(), []
    for cnd in cands:
        if not cnd or cnd in seen or not os.path.isfile(cnd):
            continue
        seen.add(cnd)
        if _supports_waveform(cnd):
            return cnd
        old.append(cnd)
    msg = ["No suitable FFmpeg found (version 4.4 or newer is needed)."]
    if old:
        msg.append("Too old: " + ", ".join(old))
    msg.append("Install it (Windows: winget install Gyan.FFmpeg | macOS: brew install ffmpeg | "
               "Linux: sudo apt install ffmpeg), open a NEW terminal, or pass --ffmpeg \"path/to/ffmpeg\".")
    sys.exit("\n".join(msg))


def make_video(cfg, frame_png, audio, out_mp4, ffmpeg_path=None):
    ffmpeg = find_ffmpeg(ffmpeg_path)
    print("Using ffmpeg:", ffmpeg)
    x1, y1, x2, y2 = WAVE_BOX
    pad = 20
    ww, wh = (x2 - x1) - 2 * pad, (y2 - y1) - 2 * pad
    ww -= ww % 2
    wh -= wh % 2
    color = "0x" + cfg["colors"]["waveform"].lstrip("#")
    fc = (f"[1:a]aformat=channel_layouts=mono,"
          f"showwaves=s={ww}x{wh}:mode=cline:rate=30:colors={color}:scale=sqrt,format=rgba[wv];"
          f"[0:v][wv]overlay={x1 + pad}:{y1 + pad}:format=auto,format=yuv420p[v]")
    cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-stats", "-y",
           "-loop", "1", "-framerate", "30", "-i", frame_png, "-i", audio,
           "-filter_complex", fc, "-map", "[v]", "-map", "1:a",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-tune", "stillimage",
           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out_mp4]
    print("Rendering video...")
    if subprocess.run(cmd).returncode != 0:
        sys.exit("Video rendering failed (see the FFmpeg message above). The image was still saved.")
    return out_mp4


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description="Turn a podcast episode into a YouTube-ready video and thumbnail.")
    ap.add_argument("--ep", type=int, required=True, help="episode number, e.g. 1")
    ap.add_argument("--title", required=True, help="episode title")
    ap.add_argument("--category", default="", help='optional category or series, e.g. "History"')
    ap.add_argument("--audio", help="audio file (mp3/wav/m4a) to also render the video")
    ap.add_argument("--config", default=os.path.join(HERE, "config.json"), help="branding config (default: config.json)")
    ap.add_argument("--out", default=os.path.join(HERE, "output"), help="output folder (default: output)")
    ap.add_argument("--ffmpeg", help="optional full path to ffmpeg if it is not found automatically")
    a = ap.parse_args()

    cfg = load_config(a.config)
    os.makedirs(a.out, exist_ok=True)
    slug = re.sub(r"[^A-Za-z0-9]+", "_", a.title).strip("_")[:50]
    prefix = re.sub(r"[^A-Za-z0-9]+", "", cfg.get("show_name", "")) or "Episode"
    base = os.path.join(a.out, f"{prefix}_EP{str(a.ep).zfill(int(cfg['number_digits']))}_{slug}")

    print("Image saved:", make_image(cfg, a.ep, a.category, a.title, base + "_thumbnail.png"))
    if a.audio:
        audio = a.audio
        if not os.path.isfile(audio) and os.path.isfile(rel(audio)):
            audio = rel(audio)
        if not os.path.isfile(audio):
            sys.exit(f"Audio file not found: {a.audio}\nPut it in {HERE} or give the full path in quotes.")
        frame = make_image(cfg, a.ep, a.category, a.title, base + "_videoframe.png", for_video=True)
        print("Video saved:", make_video(cfg, frame, audio, base + ".mp4", a.ffmpeg))


if __name__ == "__main__":
    main()
