"""Render the UKLynk presentation base video (1920x1080, 30 fps) with empty slots
for camera and screen-recording overlays. One MP4 per segment + one full MP4."""
import json, os, subprocess, sys, math
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import imageio_ffmpeg

W, H, FPS = 1920, 1080, 30
HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = r"C:\xampp\htdocs\campus-student-marketplace"
OUT = os.path.join(PROJECT, "docs", "video")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
CFG = json.load(open(os.path.join(HERE, "video_config.json"), encoding="utf-8"))
M = CFG["members"]
def _sub(o):
    if isinstance(o, str):
        for i, m in enumerate(M): o = o.replace("{m%d}" % (i + 1), m["name"])
        return o
    if isinstance(o, list): return [_sub(x) for x in o]
    if isinstance(o, dict): return {k: _sub(v) for k, v in o.items()}
    return o
CFG["segments"] = _sub(CFG["segments"])

# ---------- palette ----------
BG = (13, 16, 28); BG2 = (22, 20, 44); PANEL = (24, 28, 44); LINE = (52, 58, 84)
TEXT = (236, 239, 247); MUTED = (148, 156, 184); ACCENT = (124, 92, 255); ACCENT2 = (167, 139, 250)
SLOT_FILL = (9, 11, 20)
CAT = {"compute": (237, 113, 0), "storage": (122, 161, 22), "database": (201, 37, 209),
       "network": (140, 79, 255), "security": (221, 52, 76), "brand": ACCENT, "all": (34, 195, 166)}

F = r"C:\Windows\Fonts"
def font(name, size): return ImageFont.truetype(os.path.join(F, name), size)
REG, BOLD, SEMI, LIGHT, MONO = "segoeui.ttf", "segoeuib.ttf", "seguisb.ttf", "segoeuil.ttf", "consola.ttf"
if not os.path.exists(os.path.join(F, SEMI)): SEMI = BOLD

def ease(p): p = max(0.0, min(1.0, p)); return 1 - (1 - p) ** 3

# ---------- logo (white background -> transparent) ----------
def load_logo(size):
    im = Image.open(os.path.join(PROJECT, "img", "logo.png")).convert("RGB")
    im = im.crop((240, 270, 1010, 930))
    w, h = im.size
    px = im.load(); out = Image.new("RGBA", im.size)
    op = out.load()
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            a = 255 - min(r, g, b)
            a = max(0, min(255, int((a - 8) * 1.15)))
            op[x, y] = (r, g, b, a) if a else (0, 0, 0, 0)
    out.thumbnail((size, size), Image.LANCZOS)
    return out
LOGO_SMALL = load_logo(40); LOGO_BIG = load_logo(170)

def logo_tile(size, logo):
    tile = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    d.rounded_rectangle((0, 0, size - 1, size - 1), radius=size // 4, fill=(255, 255, 255, 255))
    tile.alpha_composite(logo, ((size - logo.width) // 2, (size - logo.height) // 2))
    return tile

# ---------- text helpers ----------
def wrap(text, fnt, width):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if fnt.getlength(t) <= width: cur = t
        else: lines.append(cur); cur = w_
    if cur: lines.append(cur)
    return lines

def text_block(d, xy, text, fnt, fill, width, gap=10):
    x, y = xy
    for ln in wrap(text, fnt, width):
        d.text((x, y), ln, font=fnt, fill=fill); y += fnt.size + gap
    return y

# ---------- element layers ----------
class El:
    """A piece of content that fades/slides in at time `t0`."""
    def __init__(self, t0, draw_fn, dur=0.55, dy=26, dynamic=False):
        self.t0, self.dur, self.dy, self.dynamic, self.fn = t0, dur, dy, dynamic, draw_fn
        if not dynamic:
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            draw_fn(layer, ImageDraw.Draw(layer))
            bbox = layer.getbbox() or (0, 0, 1, 1)
            pad = 4
            self.box = (max(0, bbox[0] - pad), max(0, bbox[1] - pad), min(W, bbox[2] + pad), min(H, bbox[3] + pad))
            self.img = layer.crop(self.box)

    def render(self, frame, p):
        if self.dynamic:
            self.fn(frame, ImageDraw.Draw(frame), ease(p)); return
        e = ease(p)
        img = self.img
        if e < 1:
            a = img.getchannel("A").point(lambda v: int(v * e))
            img = img.copy(); img.putalpha(a)
        frame.alpha_composite(img, (self.box[0], self.box[1] + int((1 - e) * self.dy)))

# ---------- shared chrome ----------
def background(seg_index, total, part, color):
    im = Image.new("RGBA", (W, H), BG + (255,))
    # soft colour glows
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(glow)
    g.ellipse((-300, 500, 700, 1400), fill=color + (60,))
    g.ellipse((1300, -400, 2300, 500), fill=ACCENT + (50,))
    glow = glow.filter(ImageFilter.GaussianBlur(180))
    im.alpha_composite(glow)
    d = ImageDraw.Draw(im)
    # top bar
    d.rectangle((0, 0, W, 76), fill=(10, 12, 22, 235))
    d.line((0, 76, W, 76), fill=LINE, width=1)
    im.alpha_composite(logo_tile(48, LOGO_SMALL), (40, 14))
    d.text((102, 18), "UKLynk", font=font(BOLD, 28), fill=TEXT)
    d.text((102 + font(BOLD, 28).getlength("UKLynk") + 14, 24), "Campus Student Marketplace on AWS", font=font(REG, 22), fill=MUTED)
    if part:
        pf = font(BOLD, 18); tw = pf.getlength(part)
        d.rounded_rectangle((W - 230 - tw, 22, W - 200, 54), radius=16, fill=color + (255,))
        d.text((W - 215 - tw, 26), part, font=pf, fill=(255, 255, 255))
    d.text((W - 170, 20), f"{seg_index:02d} / {total:02d}", font=font(SEMI, 26), fill=MUTED)
    # bottom progress
    seg_w = (W - 80) / total
    for i in range(total):
        x0 = 40 + i * seg_w
        d.rounded_rectangle((x0 + 2, H - 14, x0 + seg_w - 2, H - 8), radius=3,
                            fill=(color if i == seg_index - 1 else (ACCENT if i < seg_index - 1 else LINE)) + (255,))
    return im

def slot(d, box, label, color, sub=None):
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, radius=18, fill=SLOT_FILL + (255,), outline=LINE + (255,), width=2)
    L = 46
    for (cx, cy, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        d.line((cx + sx * 10, cy + sy * 10, cx + sx * (10 + L), cy + sy * 10), fill=color + (255,), width=5)
        d.line((cx + sx * 10, cy + sy * 10, cx + sx * 10, cy + sy * (10 + L)), fill=color + (255,), width=5)
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    lf = font(BOLD, 26 if x1 - x0 > 500 else 20)
    d.text((cx, cy - 14), label, font=lf, fill=MUTED + (255,), anchor="mm")
    d.text((cx, cy + 20), sub or f"{x1 - x0} × {y1 - y0}  at  x {x0}, y {y0}", font=font(MONO, 18), fill=(98, 106, 134, 255), anchor="mm")

def name_tag(d, x, y, w, member, color):
    d.rounded_rectangle((x, y, x + w, y + 96), radius=14, fill=PANEL + (240,))
    d.rounded_rectangle((x, y, x + 8, y + 96), radius=4, fill=color + (255,))
    d.text((x + 28, y + 14), member["name"], font=font(BOLD, 30), fill=TEXT)
    d.text((x + 28, y + 56), member["role"], font=font(REG, 22), fill=MUTED)

def kicker_title(d, x, y, kicker, title, color, width=1050, tsize=60):
    d.text((x, y), kicker.upper(), font=font(BOLD, 22), fill=color + (255,))
    return text_block(d, (x, y + 38), title, font(BOLD, tsize), TEXT, width, gap=6)

def bullet(d, x, y, text, color, width, size=37):
    f = font(REG, size)
    d.ellipse((x, y + size // 2 - 3, x + 14, y + size // 2 + 11), fill=color + (255,))
    return text_block(d, (x + 40, y), text, f, TEXT, width - 40, gap=10)

def facts_card(d, box, title, rows, color):
    x0, y0, x1, _ = box
    y = y0 + 60
    for k, v in rows:
        y += 30 + len(wrap(v, font(SEMI, 25), x1 - x0 - 48)) * 31 + 14
    d.rounded_rectangle((x0, y0, x1, y + 10), radius=16, fill=PANEL + (235,), outline=LINE + (255,), width=1)
    d.text((x0 + 24, y0 + 20), title.upper(), font=font(BOLD, 19), fill=color + (255,))
    y = y0 + 60
    for k, v in rows:
        d.text((x0 + 24, y), k, font=font(REG, 22), fill=MUTED)
        y = text_block(d, (x0 + 24, y + 30), v, font(SEMI, 25), TEXT, x1 - x0 - 48, gap=6) + 14

# ---------- layouts ----------
CAM_TALK = (1216, 120, 1824, 462)          # 608 x 342
SCREEN = (64, 112, 1408, 868)              # 1344 x 756
CAM_SCREEN = (1440, 112, 1856, 346)        # 416 x 234

def seg_talk(s, idx, total):
    color = CAT[s["cat"]]; mem = M[s["by"]]
    bg = background(idx, total, s["part"], color)
    d = ImageDraw.Draw(bg); slot(d, CAM_TALK, "CAMERA", color)
    els = [El(0.15, lambda im, d: name_tag(d, 1216, 482, 608, mem, color))]
    ty = {}
    def title(im, d): ty["y"] = kicker_title(d, 96, 130, s["kicker"], s["title"], color)
    els.append(El(0.3, title))
    y = ty["y"] + 50
    for i, b in enumerate(s["bullets"]):
        holder = {}
        def fn(im, d, b=b, y=y): holder["y"] = bullet(d, 100, y, b, color, 1040)
        els.append(El(0.9 + i * 0.45, fn)); y = holder["y"] + 34
    if s.get("facts"):
        els.append(El(0.9 + len(s["bullets"]) * 0.45, lambda im, d: facts_card(d, (1216, 598, 1824, 1030), s["facts"]["title"], s["facts"]["rows"], color)))
    return bg, els

def seg_screen(s, idx, total):
    color = CAT[s["cat"]]; mem = M[s["by"]]
    bg = background(idx, total, s["part"], color)
    d = ImageDraw.Draw(bg); slot(d, SCREEN, "SCREEN RECORDING", color); slot(d, CAM_SCREEN, "CAMERA", color)
    els = [El(0.15, lambda im, d: name_tag(d, 1440, 362, 416, mem, color))]
    els.append(El(0.3, lambda im, d: (d.text((70, 900), s["kicker"].upper(), font=font(BOLD, 22), fill=color + (255,)),
                                      d.text((70, 934), s["title"], font=font(BOLD, 48), fill=TEXT))))
    def checklist(im, d):
        d.text((1444, 488), s.get("list_title", "IN THIS DEMO").upper(), font=font(BOLD, 18), fill=color + (255,))
    els.append(El(0.6, checklist))
    y = 530
    for i, b in enumerate(s["bullets"]):
        holder = {}
        def fn(im, d, b=b, y=y, i=i):
            d.rounded_rectangle((1444, y + 2, 1474, y + 32), radius=8, outline=color + (255,), width=3)
            d.text((1459, y + 17), str(i + 1), font=font(BOLD, 18), fill=TEXT, anchor="mm")
            holder["y"] = text_block(d, (1490, y), b, font(REG, 25), TEXT, 366, gap=4)
        els.append(El(0.8 + i * 0.35, fn)); y = holder["y"] + 16
    return bg, els

GRID = {3: [(296, 176, 936, 536), (984, 176, 1624, 536), (640, 612, 1280, 972)],
        4: [(296, 176, 936, 536), (984, 176, 1624, 536), (296, 612, 936, 972), (984, 612, 1624, 972)]}[len(M)]
def seg_grid(s, idx, total):
    color = CAT["all"]
    bg = background(idx, total, s["part"], color)
    d = ImageDraw.Draw(bg)
    for i, b in enumerate(GRID): slot(d, b, f"CAMERA · MEMBER {i + 1}", CAT[M[i]["cat"]])
    els = []
    for i, (x0, y0, x1, y1) in enumerate(GRID):
        m = M[i]; c = CAT[m["cat"]]
        def fn(im, d, x0=x0, y1=y1, m=m, c=c):
            d.rounded_rectangle((x0, y1 + 10, x0 + 7, y1 + 52), radius=4, fill=c + (255,))
            d.text((x0 + 20, y1 + 8), m["name"], font=font(BOLD, 26), fill=TEXT)
            d.text((x0 + 20 + font(BOLD, 26).getlength(m["name"]) + 14, y1 + 14), m["role"], font=font(REG, 21), fill=MUTED)
        els.append(El(0.3 + i * 0.3, fn))
    els.insert(0, El(0.1, lambda im, d: d.text((W / 2, 116), s["banner"], font=font(BOLD, 52), fill=TEXT, anchor="mm")))
    return bg, els

def seg_title(s, idx, total):
    color = ACCENT
    bg = background(idx, total, "", color)
    els = [
        El(0.2, lambda im, d: im.alpha_composite(logo_tile(220, LOGO_BIG), (W // 2 - 110, 170)), dur=0.8, dy=40),
        El(0.8, lambda im, d: d.text((W // 2, 500), "UKLynk", font=font(BOLD, 120), fill=TEXT, anchor="mm")),
        El(1.2, lambda im, d: d.text((W // 2, 600), "Campus Student Marketplace on Amazon Web Services", font=font(REG, 44), fill=MUTED, anchor="mm")),
    ]
    def chips(im, d):
        items = [("EC2 · Compute", "compute"), ("S3 · Storage", "storage"), ("RDS · Database", "database"), ("VPC · Networking", "network"), ("IAM · Security", "security")]
        f = font(BOLD, 26); widths = [f.getlength(t) + 56 for t, _ in items]
        x = W / 2 - (sum(widths) + 18 * (len(items) - 1)) / 2
        for (t, c), w_ in zip(items, widths):
            d.rounded_rectangle((x, 690, x + w_, 744), radius=27, outline=CAT[c] + (255,), width=3, fill=PANEL + (255,))
            d.text((x + w_ / 2, 717), t, font=f, fill=TEXT, anchor="mm"); x += w_ + 18
    els.append(El(1.7, chips))
    els.append(El(2.3, lambda im, d: d.text((W // 2, 850), CFG["course"], font=font(SEMI, 30), fill=ACCENT2, anchor="mm")))
    return bg, els

def seg_end(s, idx, total):
    bg, els = seg_grid(s, idx, total)
    return bg, els

# ---------- architecture diagram ----------
def seg_arch(s, idx, total):
    color = CAT[s["cat"]]; mem = M[s["by"]]
    bg = background(idx, total, s["part"], color)
    d = ImageDraw.Draw(bg); slot(d, CAM_TALK, "CAMERA", color)
    els = [El(0.15, lambda im, d: name_tag(d, 1216, 482, 608, mem, color)),
           El(0.3, lambda im, d: kicker_title(d, 96, 110, s["kicker"], s["title"], color, tsize=52))]
    def box(d, b, label, c, dashed=False):
        d.rounded_rectangle(b, radius=16, outline=c + (255,), width=3, fill=c + (22,))
        d.text((b[0] + 18, b[1] + 12), label, font=font(BOLD, 21), fill=c + (255,))
    def node(d, cx, cy, title, sub, c):
        d.rounded_rectangle((cx - 120, cy - 52, cx + 120, cy + 52), radius=14, fill=PANEL + (255,), outline=c + (255,), width=3)
        d.rounded_rectangle((cx - 120, cy - 52, cx - 108, cy + 52), radius=6, fill=c + (255,))
        d.text((cx + 6, cy - 14), title, font=font(BOLD, 28), fill=TEXT, anchor="mm")
        d.text((cx + 6, cy + 20), sub, font=font(REG, 19), fill=MUTED, anchor="mm")
    cloud = (220, 270, 1180, 1030); vpc = (250, 330, 1150, 760)
    pub = (280, 400, 690, 730); priv = (720, 400, 1120, 730)
    ec2 = (485, 600); rds = (920, 600); s3 = (485, 920); users = (110, 600); igw = (250, 470)
    T = 1.2
    els += [
        El(T, lambda im, d: box(d, cloud, "AWS Cloud · us-east-1", (255, 153, 0))),
        El(T + 0.5, lambda im, d: box(d, vpc, "VPC 10.0.0.0/16", CAT["network"])),
        El(T + 1.0, lambda im, d: box(d, pub, "Public subnet · web-sg", (34, 195, 166))),
        El(T + 1.3, lambda im, d: box(d, priv, "Private subnet · db-sg", CAT["database"])),
        El(T + 1.9, lambda im, d: node(d, *ec2, "EC2", "Apache + PHP", CAT["compute"])),
        El(T + 2.3, lambda im, d: node(d, *rds, "RDS", "MySQL · private", CAT["database"])),
        El(T + 2.7, lambda im, d: node(d, *s3, "S3", "Product photos", CAT["storage"])),
        El(T + 3.1, lambda im, d: (d.ellipse((users[0] - 50, users[1] - 50, users[0] + 50, users[1] + 50), fill=PANEL + (255,), outline=TEXT + (255,), width=3),
                                   d.text((users[0], users[1]), "Users", font=font(BOLD, 22), fill=TEXT, anchor="mm"))),
        El(T + 3.4, lambda im, d: (d.rounded_rectangle((igw[0] - 24, igw[1] - 24, igw[0] + 24, igw[1] + 24), radius=8, fill=CAT["network"] + (255,)),
                                   d.text((igw[0], igw[1]), "IGW", font=font(BOLD, 15), fill=(255, 255, 255), anchor="mm"))),
    ]
    def arrow(pts, label, c, lp):
        segs = list(zip(pts, pts[1:])); L = sum(math.dist(a, b) for a, b in segs)
        def fn(im, d, p):
            left = L * p
            for a, b in segs:
                l = math.dist(a, b)
                if left <= 0: break
                t = min(1, left / l); e = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
                d.line((a, e), fill=c + (255,), width=5); left -= l
                end, start = e, a
            if p >= 1:
                ang = math.atan2(end[1] - start[1], end[0] - start[0])
                tip = [end, (end[0] - 20 * math.cos(ang - 0.45), end[1] - 20 * math.sin(ang - 0.45)),
                       (end[0] - 20 * math.cos(ang + 0.45), end[1] - 20 * math.sin(ang + 0.45))]
                d.polygon(tip, fill=c + (255,))
                if not label: return
                f = font(BOLD, 19); tw = f.getlength(label)
                d.rounded_rectangle((lp[0] - tw / 2 - 12, lp[1] - 16, lp[0] + tw / 2 + 12, lp[1] + 16), radius=16, fill=BG + (255,), outline=c + (255,), width=2)
                d.text(lp, label, font=f, fill=TEXT, anchor="mm")
        return fn
    els += [
        El(T + 3.9, arrow([(160, 600), (250, 600), (250, 498)], "HTTP 80", TEXT, (178, 650)), dur=0.7, dynamic=True),
        El(T + 4.6, arrow([(274, 470), (300, 470), (365, 470), (365, 548)], "", TEXT, (0, 0)), dur=0.5, dynamic=True),
        El(T + 5.2, arrow([(605, 600), (800, 600)], "MySQL 3306", CAT["database"], (702, 560)), dur=0.7, dynamic=True),
        El(T + 6.0, arrow([(485, 652), (485, 868)], "IAM role", CAT["security"], (485, 812)), dur=0.7, dynamic=True),
    ]
    els.append(El(T + 6.8, lambda im, d: facts_card(d, (1216, 598, 1824, 1030), "Request flow", [
        ("1  Browser → EC2", "through the Internet Gateway on port 80"),
        ("2  EC2 → RDS", "private network, port 3306, web-sg only"),
        ("3  EC2 → S3", "IAM role signs a 60-minute photo link")], color)))
    return bg, els

LAYOUTS = {"talk": seg_talk, "screen": seg_screen, "grid": seg_grid, "title": seg_title, "end": seg_end, "arch": seg_arch}

# ---------- render ----------
def render_segment(args):
    i, s, total = args
    bg, els = LAYOUTS[s["layout"]](s, i + 1, total)
    name = f"{i + 1:02d}_{s['id']}.mp4"
    path = os.path.join(OUT, "segments", name)
    n = int((float(os.environ["PREVIEW_SECONDS"]) if os.environ.get("PREVIEW_SECONDS") else s["seconds"]) * FPS)
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-shortest",
           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-tune", "stillimage", "-pix_fmt", "yuv420p", "-g", "60",
           "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", path + ".part.mp4"]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    baked = bg.copy(); pending = sorted(els, key=lambda e: e.t0); last_bytes = None
    for f in range(n):
        t = f / FPS
        # bake finished elements
        while pending and t >= pending[0].t0 + pending[0].dur:
            pending[0].render(baked, 1.0); pending.pop(0); last_bytes = None
        active = [e for e in pending if t >= e.t0]
        if active:
            frame = baked.copy()
            for e in active: e.render(frame, (t - e.t0) / e.dur)
            data = frame.convert("RGB").tobytes()
        else:
            if last_bytes is None: last_bytes = baked.convert("RGB").tobytes()
            data = last_bytes
        proc.stdin.write(data)
    proc.stdin.close()
    if proc.wait() != 0: raise RuntimeError("ffmpeg failed for " + name)
    os.replace(path + ".part.mp4", path)
    for e in pending: e.render(baked, 1.0)
    baked.convert("RGB").save(os.path.join(OUT, "previews", name.replace(".mp4", ".png")))
    return name

if __name__ == "__main__":
    segs = CFG["segments"]
    only = sys.argv[1:]  # optional: render only some segment ids (preview mode)
    os.makedirs(os.path.join(OUT, "segments"), exist_ok=True); os.makedirs(os.path.join(OUT, "previews"), exist_ok=True)
    jobs = [(i, s, len(segs)) for i, s in enumerate(segs) if not only or s["id"] in only]
    with Pool(min(6, os.cpu_count() or 2)) as pool:
        for name in pool.imap_unordered(render_segment, jobs): print("done", name, flush=True)
    if not only:
        lst = os.path.join(OUT, "segments", "list.txt")
        with open(lst, "w") as fh:
            for i, s in enumerate(segs): fh.write(f"file '{i + 1:02d}_{s['id']}.mp4'\n")
        subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                        "-movflags", "+faststart", os.path.join(OUT, "UKLynk_presentation_base_FULL.mp4")], check=True)
        os.remove(lst)
        print("full video done")
