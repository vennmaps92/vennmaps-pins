"""County in 15 Seconds renderer.  usage: r_county.py ST [test times...]"""
from s2_common import *
import s2_county

POLY = json.load(open(P + "county15.json"))


def render(st):
    name = NAMES[st]
    cname, facts = s2_county.C[st]
    parts = [f"{cname}, {name}, in fifteen seconds!"] + facts + ["Is this your county? Comment below!"]
    s, total, wav = timing("county", st, parts)
    T_OUT = s[4]
    T_END = total + 0.25
    T_TAG = total + 0.4
    T_TOTAL = T_TAG + TAG_LEN + 0.6
    base = np.asarray(Image.open(f"{DATA}states/{st}/base_counties.png").convert("RGB")).copy()
    mv = MapView(base, 360)
    BW, BH = mv.BW, mv.BH
    p = pix(st)
    rings = [[topix(p, x, y) for x, y in r] for r in POLY[st]]
    xs = [q[0] for r in rings for q in r]; ys = [q[1] for r in rings for q in r]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    bw, bh = max(max(xs) - min(xs), 1), max(max(ys) - min(ys), 1)
    Z = max(1.0, min(4.0, min(BW / (bw * 2.4), BH / (bh * 2.4))))
    end = Endcard(vintage_end(st), f"Every county in {name}", "VennMaps on Etsy", "12x18 & 24x36 · Free US shipping")
    t_hi = s[0] + 0.6
    t_in, t_back = s[1] - 0.4, T_OUT - 0.2
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rectangle([mv.mx, mv.my, mv.mx + mv.mw, mv.my + mv.mh], fill=255)
    mask_np = np.asarray(mask)

    def view(t):
        if t < t_in:
            u = 0
        elif t < t_back:
            u = ease((t - t_in) / 1.0)
        else:
            u = 1 - ease((t - t_back) / 0.9)
        z = 1 + (Z - 1) * u
        mv.set(z, (BW / 2 + (cx - BW / 2) * u, BH / 2 + (cy - BH / 2) * u))

    def frame(t):
        if t >= T_END + 0.85 and end.final is not None:
            return end.final
        img = Image.new("RGBA", (W, H), CREAM + (255,))
        view(t)
        rr = mv.crop()
        img.paste(mv.render(base[rr[1]:rr[3], rr[0]:rr[2]], rr), (mv.mx, mv.my))
        if t >= t_hi:
            a = ramp(t, t_hi, t_hi + 0.5)
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)
            for r in rings:
                pts = [mv.to_screen(q) for q in r]
                if len(pts) > 2:
                    d.polygon(pts, fill=RED + (int(150 * a),))
                    d.line(pts + [pts[0]], fill=RED + (int(255 * a),), width=4)
            ov.putalpha(Image.fromarray(np.minimum(np.asarray(ov.getchannel("A")), mask_np)))
            img.alpha_composite(ov)
        tc(img, 150, name.upper(), "B", 78, INK, ramp(t, 0, 0.4), letter=2)
        tc(img, 250, "COUNTY IN 15 SECONDS", "B", 80, RED, ramp(t, 0.3, 0.7), letter=3)
        if t < T_OUT:
            left = max(0, 15 - int(t * 15 / max(T_OUT, 1)))
            tc(img, 368, f"0:{left:02d}", "B", 52, INK, ramp(t, 0.5, 0.9), letter=2)
        y = mv.cap_y
        big = 92 if len(cname) < 15 else (76 if len(cname) < 21 else 62)
        if t < s[1] - 0.15:
            tc(img, y, cname.upper(), "B", big, RED, ramp(t, t_hi - 0.2, t_hi + 0.2), letter=3)
        elif t < T_OUT - 0.1:
            i = max(k for k in range(1, 4) if t >= s[k] - 0.15)
            tc(img, y - 10, cname.upper(), "B", 60, RED, 1.0, letter=3)
            nxt = s[i + 1]
            a = ramp(t, s[i] - 0.15, s[i] + 0.15) * (1 - ramp(t, nxt - 0.3, nxt - 0.12))
            for j, line in enumerate(wrap(facts[i - 1], "I", 58, 980)[:3]):
                tc(img, y + 85 + j * 70, line, "I", 58, INK, a)
        else:
            a = ramp(t, T_OUT - 0.1, T_OUT + 0.2)
            tc(img, y + 20, "Is this your county?", "B", 80, INK, a)
            tc(img, y + 125, "Comment below", "I", 56, RED, ramp(t, T_OUT + 0.4, T_OUT + 0.7))
        brand(img)
        return end.draw(img, t, T_END)
    return frame, T_TOTAL, [(wav, 0, 0, None), (TAG, T_TAG, 0, None)]


def main(st, test=None):
    frame, T, aud = render(st)
    if test:
        for t in test:
            frame(t).convert("RGB").save(f"/tmp/county_{st}_{t}.jpg", quality=85)
        print(T)
        return
    encode(frame, T, aud, f"{OUT}{st}_county_in_15.mp4")


if __name__ == "__main__":
    main(sys.argv[1], [float(x) for x in sys.argv[2:]] or None)
