"""Generalized renderers for the Jessie map series (all states). Rebuilt Dec 7 2026."""
import sys, json, math, subprocess, os, re, functools
import numpy as np
from PIL import Image, ImageDraw, ImageFont

Image.MAX_IMAGE_PIXELS = None
W, H, FPS = 1080, 1920, 30
CREAM = (246, 240, 224)
INK = (58, 50, 38)
RED = (162, 59, 42)
NAVY = (20, 70, 140)
ORNG = (196, 84, 36)
P = "/home/claude/pilots/"
DATA = P + "data/"
AUD = P + "aud/"
OUT = P + "out/"
CRF = "23"
NAMES = json.load(open(P + "names48.json"))
TAG = DATA + "audio/tag.mp3"
TAG_LEN = 3.40


@functools.lru_cache(None)
def font(name, size):
    return ImageFont.truetype(P + {"R": "BOD_R.TTF", "B": "BOD_B.TTF", "I": "BOD_I.TTF", "BI": "BOD_BI.TTF"}[name], size)


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def ramp(t, a, b):
    if b <= a:
        return 1.0 if t >= a else 0.0
    return ease((t - a) / (b - a))


@functools.lru_cache(4096)
def sprite(txt, fk, size, fill, letter=0, stroke=0):
    f = font(fk, size)
    d0 = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    if letter:
        ws = [d0.textlength(c, font=f) for c in txt]
        tw = sum(ws) + letter * (len(txt) - 1)
    else:
        tw = d0.textlength(txt, font=f)
    h = int(size * 1.45) + 2 * stroke
    im = Image.new("RGBA", (int(tw) + 4 + 2 * stroke, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if letter:
        x = 2 + stroke
        for c, w_ in zip(txt, ws):
            d.text((x, stroke), c, font=f, fill=fill + (255,))
            x += w_ + letter
    else:
        d.text((2 + stroke, stroke), txt, font=f, fill=fill + (255,), stroke_width=stroke,
               stroke_fill=(255, 255, 255, 255) if stroke else None)
    return im


def fade(im, a):
    if a >= 1:
        return im
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    return im


def put(img, sp, x, y, a=1.0):
    if a <= 0:
        return
    img.alpha_composite(fade(sp, a), (int(x), int(y)))


def tc(img, y, txt, fk, size, fill=INK, a=1.0, letter=0, maxw=1020):
    if a <= 0:
        return
    sp = sprite(txt, fk, size, fill, letter)
    while sp.size[0] > maxw and size > 20:
        size -= 4
        sp = sprite(txt, fk, size, fill, letter)
    put(img, sp, (W - sp.size[0]) / 2, y, a)


def wrap(txt, fk, size, maxw):
    f = font(fk, size)
    d = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    words, lines, cur = txt.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if d.textlength(t, font=f) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = w_
    lines.append(cur)
    return lines


def brand(img):
    tc(img, 1800, "VennMaps", "I", 40, INK)


def fit(im, bw, bh):
    s = min(bw / im.size[0], bh / im.size[1])
    return im.resize((int(im.size[0] * s), int(im.size[1] * s)), Image.LANCZOS)


class Endcard:
    def __init__(self, product, l1, l2, l3):
        self.prod = fit(product.convert("RGB"), 920, 1110).convert("RGBA")
        self.l = (l1, l2, l3)
        self.final = None

    def draw(self, img, t, t0):
        a = ramp(t, t0, t0 + 0.5)
        if a <= 0:
            return img
        if t >= t0 + 0.85 and self.final is not None:
            return self.final.copy()
        veil = Image.new("RGBA", img.size, CREAM + (int(255 * a),))
        img.alpha_composite(veil)
        s = 0.94 + 0.06 * ease_out((t - t0) / 0.8)
        pw, ph = int(self.prod.size[0] * s), int(self.prod.size[1] * s)
        p = self.prod.resize((pw, ph), Image.BILINEAR)
        put(img, p, (W - pw) // 2, 300 + (1150 - ph) // 2, a)
        tc(img, 1500, self.l[0], "B", 64, INK, a)
        tc(img, 1585, self.l[1], "B", 64, INK, a)
        tc(img, 1690, self.l[2], "R", 40, RED, a)
        brand(img)
        if t >= t0 + 0.85:
            self.final = img.copy()
        return img


class Writer:
    def __init__(self, path):
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                                   "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", CRF,
                                   "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
        self.last = None
        self.lastb = None

    def write(self, img):
        if img is self.last:
            b = self.lastb
        else:
            b = img.convert("RGB").tobytes()
            self.last, self.lastb = img, b
        self.p.stdin.write(b)

    def close(self):
        self.p.stdin.close()
        assert self.p.wait() == 0


def build_audio(parts, total, out):
    """parts: list of (path, start_sec, trim_a, trim_b or None)."""
    args = ["ffmpeg", "-v", "error", "-y"]
    fl = []
    for i, (p, st, a, b) in enumerate(parts):
        args += ["-i", p]
        tr = f"atrim={a}" + (f":{b}" if b is not None else "")
        ms = int(st * 1000)
        fl.append(f"[{i}:a]aformat=sample_rates=44100:channel_layouts=stereo,{tr},asetpts=PTS-STARTPTS,adelay={ms}|{ms}[a{i}]")
    fl.append("".join(f"[a{i}]" for i in range(len(parts))) + f"amix=inputs={len(parts)}:normalize=0:duration=longest,apad,atrim=0:{total:.3f}[o]")
    args += ["-filter_complex", ";".join(fl), "-map", "[o]", "-c:a", "pcm_s16le", out]
    subprocess.run(args, check=True)


def mux(video, audio, out):
    tmp = out[:-4] + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-i", audio, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", tmp], check=True)
    os.replace(tmp, out)


def poss(name):
    return name.upper() + ("'" if name.upper().endswith("S") else "'S")


class MapView:
    """Base image shown in a fit box at (500..1380); zoomable by (zoom, center)."""
    TOP, BOXW, BOXH = 500, 1040, 880

    def __init__(self, base_arr, cap=330):
        self.arr = base_arr
        self.BH, self.BW = base_arr.shape[:2]
        s = min(self.BOXW / self.BW, self.BOXH / self.BH)
        self.mw, self.mh = int(self.BW * s), int(self.BH * s)
        self.mx = (W - self.mw) // 2
        block = self.mh + 60 + cap
        self.my = 420 + max(0, (1340 - block) // 2)
        self.cap_y = self.my + self.mh + 60
        self.view = (0, 0, self.BW, self.BH)

    def set(self, z, c):
        bw, bh = self.BW / z, self.BH / z
        x0 = min(max(c[0] - bw / 2, 0), self.BW - bw)
        y0 = min(max(c[1] - bh / 2, 0), self.BH - bh)
        self.view = (x0, y0, bw, bh)

    def crop(self):
        x0, y0, bw, bh = self.view
        rx0, ry0 = int(x0), int(y0)
        rx1, ry1 = min(self.BW, int(math.ceil(x0 + bw)) + 1), min(self.BH, int(math.ceil(y0 + bh)) + 1)
        return (rx0, ry0, rx1, ry1)

    def render(self, region, r):
        x0, y0, bw, bh = self.view
        key = (round(x0, 2), round(y0, 2), round(bw, 2), round(bh, 2))
        if getattr(self, "_ck", None) == key:
            return self._cv
        self._ck = key
        im = Image.fromarray(region)
        self._cv = im.resize((self.mw, self.mh), Image.BICUBIC,
                             box=(x0 - r[0], y0 - r[1], x0 - r[0] + bw, y0 - r[1] + bh), reducing_gap=2.0)
        return self._cv

    def to_screen(self, p):
        x0, y0, bw, bh = self.view
        return (self.mx + (p[0] - x0) * self.mw / bw, self.my + (p[1] - y0) * self.mh / bh)


def align(starts, total, parts_len):
    """Choose len(parts_len) segment starts from detected starts to best fit expected lengths."""
    N, K = len(starts), len(parts_len)
    rate = total / sum(parts_len)
    exp = [l * rate for l in parts_len]

    @functools.lru_cache(None)
    def f(k, i):
        best = (1e18, None)
        opts = range(i + 1, N) if k < K - 1 else [N]
        for j in opts:
            e = starts[j] if j < N else total
            c = (e - starts[i] - exp[k]) ** 2
            if k < K - 1:
                if N - j < K - 1 - k:
                    continue
                c += f(k + 1, j)[0]
            if c < best[0]:
                best = (c, j)
        return best
    if N < K:
        acc, out = 0, []
        for e in exp:
            out.append(round(acc, 2)); acc += e
        return out
    idx, i = [0], 0
    for k in range(K - 1):
        j = f(k, i)[1]
        idx.append(j)
        i = j
    return [starts[x] for x in idx]
