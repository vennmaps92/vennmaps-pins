"""Face-off, round 2 renderer (two neighbour states, five scored rounds, bonus vote).  usage: r_faceoff2.py A-B [test times...]"""
from s2_common import *
from n2w import expand
SPEED = 1.1

FS = json.load(open(P + "fo2_scripts.json"))
SRC = P + "fo2data/"
CA, CB = NAVY, ORNG
GREY = (150, 140, 125)


def fo_timing(pair):
    src = f"{SEG}fo2_{pair}.mp3"
    dst = f"{AUD}fo2_{pair}.wav"
    starts, total = tighten(src, "/tmp/fo2_t_" + pair + ".wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "/tmp/fo2_t_" + pair + ".wav", "-af", f"atempo={SPEED}", dst], check=True)
    parts = [re.sub(r"\[[a-z]+\]\s*", "", p) for p in FS[pair]["parts"]]
    st = align(starts, total, [len(expand(p)) + 10 for p in parts])
    return [round(x / SPEED, 2) for x in st], round(total / SPEED, 2), dst


def state_img(st, bw, bh):
    im = Image.open(f"{DATA}states/{st}/base_rivers.png").convert("RGB")
    return fit(im, bw, bh).convert("RGBA")


def fit_text(txt, fk, size, maxw, fill, letter=0):
    sp = sprite(txt, fk, size, fill, letter)
    while sp.size[0] > maxw and size > 24:
        size -= 3
        sp = sprite(txt, fk, size, fill, letter)
    return sp


def putc(img, sp, cx, y, a=1.0):
    put(img, sp, cx - sp.size[0] / 2, y, a)


def render(pair):
    st13, total, wav = fo_timing(pair)
    d = json.load(open(SRC + pair + ".json"))
    A, B = d["a"], d["b"]
    AN, BN = d["a_name"], d["b_name"]
    mapA, mapB = state_img(A, 470, 400), state_img(B, 470, 400)
    pa = Image.open(f"{DATA}states/{A}/poster.jpg").convert("RGB")
    pb = Image.open(f"{DATA}states/{B}/poster.jpg").convert("RGB")
    ra, rb = pa.size[0] / pa.size[1], pb.size[0] / pb.size[1]
    G = 24
    Hh = min(1110, (920 - G) / (ra + rb))
    Wv = min(920, (1110 - G) / (1 / ra + 1 / rb))
    if Hh * Hh * (ra + rb) >= Wv * Wv * (1 / ra + 1 / rb):
        fa = pa.resize((int(Hh * ra), int(Hh)), Image.LANCZOS); fb = pb.resize((int(Hh * rb), int(Hh)), Image.LANCZOS)
        comp = Image.new("RGB", (fa.size[0] + fb.size[0] + G, int(Hh)), CREAM)
        comp.paste(fa, (0, 0)); comp.paste(fb, (fa.size[0] + G, 0))
    else:
        fa = pa.resize((int(Wv), int(Wv / ra)), Image.LANCZOS); fb = pb.resize((int(Wv), int(Wv / rb)), Image.LANCZOS)
        comp = Image.new("RGB", (int(Wv), fa.size[1] + fb.size[1] + G), CREAM)
        comp.paste(fa, (0, 0)); comp.paste(fb, (0, fa.size[1] + G))
    end = Endcard(comp, f"{AN} & {BN}", "VennMaps on Etsy", "12x18 & 24x36 · Free US shipping")
    R = d["rounds"]
    tag = fit_text(d["tagline"], "I", 40, 1000, INK)
    t_rounds = [(st13[1 + 2 * i], st13[2 + 2 * i]) for i in range(5)]
    T_FINAL, T_BONUS = st13[11], st13[12]
    T_END = total + 0.25
    T_TAG = total + 0.4
    T_TOTAL = T_TAG + TAG_LEN + 0.6
    sa_f = sum(1 for r in R if r["win"] == "a"); sb_f = 5 - sa_f
    winner = "a" if sa_f > sb_f else "b"
    hA = fit_text(AN.upper(), "B", 60, 420, CA, 2)
    hB = fit_text(BN.upper(), "B", 60, 420, CB, 2)

    def score_at(t):
        sa = sum(1 for i, r in enumerate(R) if r["win"] == "a" and t >= t_rounds[i][1])
        sb = sum(1 for i, r in enumerate(R) if r["win"] == "b" and t >= t_rounds[i][1])
        return sa, sb

    def frame(t):
        if t >= T_END + 0.85 and end.final is not None:
            return end.final
        img = Image.new("RGBA", (W, H), CREAM + (255,))
        d_ = ImageDraw.Draw(img)
        a0 = ramp(t, 0, 0.4)
        putc(img, hA, 270, 110, a0)
        putc(img, hB, 810, 110, a0)
        putc(img, sprite("vs", "BI", 56, RED), 540, 108, a0)
        if t < st13[1]:
            putc(img, tag, 540, 920, ramp(t, 0.5, 0.9) * (1 - ramp(t, st13[1] - 0.3, st13[1])))
        # maps
        g = ease((t - T_FINAL) / 0.8) if t >= T_FINAL else 0
        for side, mp, cx in (("a", mapA, 270), ("b", mapB, 810)):
            s = 1 + (0.12 * g if side == winner else -0.12 * g)
            al = 1 - (0.55 * g if side != winner else 0)
            im = mp if abs(s - 1) < 1e-3 else mp.resize((int(mp.size[0] * s), int(mp.size[1] * s)), Image.BILINEAR)
            put(img, im, cx - im.size[0] / 2, 430 - im.size[1] / 2, al * ramp(t, 0.1, 0.6))
        # scoreboard
        sa, sb = score_at(t)
        d_.rectangle([170, 690, 370, 696], fill=CA)
        d_.rectangle([710, 690, 910, 696], fill=CB)
        for k, (v, cx, col) in enumerate(((sa, 270, CA), (sb, 810, CB))):
            last = max([t_rounds[i][1] for i, r in enumerate(R) if r["win"] == ("a", "b")[k] and t >= t_rounds[i][1]] or [-9])
            pop = 1 + 0.35 * (1 - ease_out((t - last) / 0.4)) if t - last < 0.4 else 1
            putc(img, sprite(str(v), "B", int(120 * pop), col), cx, 715 - (pop - 1) * 60)
        putc(img, sprite("SCORE", "B", 30, INK, 6), 540, 785)
        # rounds
        cur = None
        for i, (t0, t1) in enumerate(t_rounds):
            if t >= t0 - 0.15:
                cur = i
        if cur is not None and t < T_FINAL:
            r = R[cur]
            t0, t1 = t_rounds[cur]
            nxt = t_rounds[cur + 1][0] if cur < 4 else T_FINAL
            ap = ramp(t, t0 - 0.15, t0 + 0.2) * (1 - ramp(t, nxt - 0.35, nxt - 0.15))
            putc(img, sprite(f"ROUND {cur + 1}", "B", 36, RED, 8), 540, 1010, ap)
            putc(img, fit_text(r["t"], "B", 76, 1000, INK, 2), 540, 1060, ap)
            win = r["win"]
            pd = ramp(t, t1 - 0.05, t1 + 0.25)
            for k, (side, cx, col) in enumerate((("a", 270, CA), ("b", 810, CB))):
                v = r[side]
                dim = 1 - 0.5 * pd * (0 if win == side else 1)
                av = ap * ramp(t, t0 + 0.2 * k, t0 + 0.4 + 0.2 * k)
                putc(img, fit_text(v[2], "B", 70, 470, col), cx, 1195, av * dim)
                if v[0]:
                    putc(img, fit_text(v[0], "I", 38, 470, INK), cx, 1290, av * dim)
                if win == side and pd > 0:
                    st_ = sprite("POINT!", "B", int(64 + 24 * (1 - pd)), RED, 6)
                    putc(img, st_, cx, 1540 - (1 - pd) * 12, ap * pd)
            va, vb = float(r["a"][1]), float(r["b"][1])
            mx = max(va, vb, 1e-9)
            gg = ease_out((t - t0 - 0.3) / 1.0) if t > t0 + 0.3 else 0
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); do = ImageDraw.Draw(ov)
            if r["kind"] == "dots":
                for k, (v, y, col) in enumerate(((va, 1380, CA), (vb, 1460, CB))):
                    n = int(round(v)); shown = int(round(n * gg))
                    if n == 0:
                        putc(img, sprite("none", "I", 40, col), 540, y - 10, ap * gg)
                    for j in range(shown):
                        x = 540 - (n - 1) * 34 + j * 68
                        do.ellipse([x - 24, y - 14, x + 24, y + 34], fill=col + (int(255 * ap),))
            else:
                for k, (v, y, col) in enumerate(((va, 1370, CA), (vb, 1440, CB))):
                    L = 900 * (v / mx) * gg
                    if L > 1:
                        do.rectangle([90, y, 90 + L, y + 44], fill=col + (int(255 * ap),))
                    putc(img, sprite((A, B)[k], "B", 30, col), 60, y + 4, ap)
            img.alpha_composite(ov)
        if T_FINAL <= t < T_BONUS + 0.1:
            af = ramp(t, T_FINAL, T_FINAL + 0.3) * (1 - ramp(t, T_BONUS - 0.25, T_BONUS))
            putc(img, sprite("FINAL SCORE", "B", 44, RED, 8), 540, 1030, af)
            wn = AN if winner == "a" else BN
            putc(img, fit_text(f"{wn.upper()} WINS!", "B", 96, 1000, CA if winner == "a" else CB, 3), 540, 1110, af)
            putc(img, sprite(f"{sa_f} – {sb_f}", "B", 80, INK), 540, 1260, af)
        if t >= T_BONUS - 0.1:
            b = d["bonus"]
            ab = ramp(t, T_BONUS - 0.1, T_BONUS + 0.3)
            putc(img, sprite("BONUS ROUND", "B", 40, RED, 8), 540, 1000, ab)
            putc(img, fit_text(b["title"], "B", 68, 1000, INK, 2), 540, 1055, ab)
            for k, (opt, cx, col) in enumerate(((b["a"], 270, CA), (b["b"], 810, CB))):
                ao = ab * ramp(t, T_BONUS + 0.3 + 0.3 * k, T_BONUS + 0.7 + 0.3 * k)
                for j, line in enumerate(wrap(opt[0], "B", 54, 440)[:2]):
                    putc(img, fit_text(line, "B", 54, 460, col), cx, 1170 + j * 66, ao)
            putc(img, sprite("or", "BI", 52, RED), 540, 1178, ab)
            putc(img, fit_text(b["q"], "B", 56, 1000, INK), 540, 1400, ramp(t, T_BONUS + 1.0, T_BONUS + 1.4))
            putc(img, fit_text(b["cta"], "B", 54, 1000, RED), 540, 1490, ramp(t, T_BONUS + 1.4, T_BONUS + 1.8))
        brand(img)
        return end.draw(img, t, T_END)
    return frame, T_TOTAL, [(wav, 0, 0, None), (TAG, T_TAG, 0, None)]


def main(pair, test=None):
    frame, T, aud = render(pair)
    if test:
        for t in test:
            frame(t).convert("RGB").save(f"/tmp/fo2_{pair}_{t}.jpg", quality=85)
        print(T)
        return
    encode(frame, T, aud, f"{OUT}{pair}_faceoff_2.mp4")


if __name__ == "__main__":
    main(sys.argv[1], [float(x) for x in sys.argv[2:]] or None)
