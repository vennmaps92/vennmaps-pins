"""Shared helpers for the Dec 2026 series."""
import re
from series import *
from tighten import tighten
from tm import topix

SEG = P + "s2aud/seg/"


def timing(series, key, parts):
    src = f"{SEG}{series}_{key}.mp3"
    dst = f"{AUD}s2_{series}_{key}.wav"
    starts, total = tighten(src, dst)
    st = align(starts, total, [len(p) + 6 for p in parts])
    return st, total, dst


def pix(st):
    return json.load(open(f"{DATA}states/{st}/pix.json"))


def ring(d, x, y, r, col, w=6):
    d.ellipse([x - r, y - r, x + r, y + r], outline=col, width=w)


def pin(d, x, y, s, col):
    r = 13 * s
    d.ellipse([x - r - 4, y - 2.6 * r - r - 4, x + r + 4, y - 2.6 * r + r + 4], fill=(255, 255, 255))
    d.polygon([(x - r * 0.8, y - 2.4 * r), (x + r * 0.8, y - 2.4 * r), (x, y)], fill=col)
    d.ellipse([x - r, y - 2.6 * r - r, x + r, y - 2.6 * r + r], fill=col)
    d.ellipse([x - r * 0.38, y - 2.6 * r - r * 0.38, x + r * 0.38, y - 2.6 * r + r * 0.38], fill=(255, 255, 255))


def vintage_end(st):
    return Image.open(f"/home/claude/reels/hist/end/{st}.jpg")


def encode(frame, T, audio_parts, out):
    v = out[:-4] + "_v.mp4"
    w = Writer(v)
    for i in range(int(T * FPS)):
        w.write(frame(i / FPS))
    w.close()
    a = out[:-4] + "_a.wav"
    build_audio(audio_parts, T, a)
    mux(v, a, out)
    os.remove(v); os.remove(a)
