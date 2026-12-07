"""Ghost Towns / Weird Borders renderer: one place on the state map, three facts.
usage: r_spot.py ghost|border ST [test times...]"""
from s2_common import *
import s2_ghost, s2_border

CFG = {
    "ghost": dict(mod=s2_ghost.G, base="base_rivers.png", head="GHOST TOWN", intro=lambda t, n: f"This is a real ghost town: {t}, {n}.",
                  outro=("Would you visit?", "Comment below"), out="ghost_town", zoom=2.4),
    "border": dict(mod=s2_border.B, base="base_counties.png", head="WEIRD BORDER", intro=lambda t, n: f"{n} has a weird border.",
                   outro=("Did you know that?", "Comment below"), out="weird_border", zoom=1.9),
}


def render(kind, st):
    c = CFG[kind]
    name = NAMES[st]
    label, la, lo, facts = c["mod"][st]
    parts = [c["intro"](label, name)] + facts + [c["outro"][0] + " Comment below!"]
    s, total, wav = timing(kind, st, parts)
    T_OUT = s[4]
    T_END = total + 0.25
    T_TAG = total + 0.4
    T_TOTAL = T_TAG + TAG_LEN + 0.6
    base = np.asarray(Image.open(f"{DATA}states/{st}/{c['base']}").convert("RGB")).copy()
    mv = MapView(base, 360)
    BW, BH = mv.BW, mv.BH
    px, py = topix(pix(st), lo, la)
    px, py = min(max(px, 0), BW - 1), min(max(py, 0), BH - 1)
    if kind == "ghost":
        end = Endcard(vintage_end(st), f"Every town in {name}", "VennMaps on Etsy", "12x18 & 24x36 · Free US shipping")
    else:
        end = Endcard(Image.open(f"{DATA}states/{st}/poster.jpg"), f"Every river in {name}", "VennMaps on Etsy",
                      "12x18 & 24x36 · Free US shipping")
    Z = c["zoom"]
    t_in, t_back = s[1] - 0.3, T_OUT - 0.2

    def view(t):
        if t < t_in:
            u = 0
        elif t < t_back:
            u = ease((t - t_in) / 1.0)
        else:
            u = 1 - ease((t - t_back) / 0.9)
        z = 1 + (Z - 1) * u
        mv.set(z, (BW / 2 + (px - BW / 2) * u, BH / 2 + (py - BH / 2) * u))

    t_mark = s[0] + 0.8

    def frame(t):
        if t >= T_END + 0.85 and end.final is not None:
            return end.final
        img = Image.new("RGBA", (W, H), CREAM + (255,))
        view(t)
        rr = mv.crop()
        img.paste(mv.render(base[rr[1]:rr[3], rr[0]:rr[2]], rr), (mv.mx, mv.my))
        if t >= t_mark:
            lab = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(lab)
            x, y = mv.to_screen((px, py))
            k = (t - t_mark) / 0.45
            if kind == "ghost":
                dropy = (1 - ease_out(min(k, 1))) * 160
                pin(d, x, y - dropy, 1.5, RED)
            else:
                ph = (t - t_mark) % 1.4 / 1.4
                ring(d, x, y, 22 + 50 * ph, RED + (int(255 * (1 - ph)),), 6)
                ring(d, x, y, 26, RED, 8)
            sp = sprite(label, "B", 44, INK, 0, 4)
            ly = y - 62 if kind == "ghost" else y - 30
            if x + 30 + sp.size[0] < mv.mx + mv.mw - 4:
                lx = x + 30
            elif x - 30 - sp.size[0] > mv.mx + 4:
                lx = x - 30 - sp.size[0]
            else:
                lx = min(max(x - sp.size[0] / 2, 20), W - 20 - sp.size[0])
                ly = y + 40 if y + 100 < mv.my + mv.mh else y - 140
            put(lab, sp, lx, ly, min(1, max(0, k)))
            img.alpha_composite(lab)
        tc(img, 150, name.upper(), "B", 78, INK, ramp(t, 0, 0.4), letter=2)
        tc(img, 250, c["head"], "B", 96, RED, ramp(t, 0.3, 0.7), letter=4)
        y = mv.cap_y
        if t < s[1] - 0.15:
            tc(img, y, label.upper(), "B", 92 if len(label) < 16 else 72, RED, ramp(t, t_mark - 0.2, t_mark + 0.2), letter=3)
        elif t < T_OUT - 0.1:
            i = max(k for k in range(1, 4) if t >= s[k] - 0.15)
            tc(img, y - 10, label.upper(), "B", 60, RED, 1.0, letter=3)
            nxt = s[i + 1]
            a = ramp(t, s[i] - 0.15, s[i] + 0.15) * (1 - ramp(t, nxt - 0.3, nxt - 0.12))
            for j, line in enumerate(wrap(facts[i - 1], "I", 56, 980)[:3]):
                tc(img, y + 85 + j * 68, line, "I", 56, INK, a)
        else:
            a = ramp(t, T_OUT - 0.1, T_OUT + 0.2)
            tc(img, y + 20, c["outro"][0], "B", 84, INK, a)
            tc(img, y + 130, c["outro"][1], "I", 56, RED, ramp(t, T_OUT + 0.4, T_OUT + 0.7))
        brand(img)
        return end.draw(img, t, T_END)
    return frame, T_TOTAL, [(wav, 0, 0, None), (TAG, T_TAG, 0, None)]


def main(kind, st, test=None):
    frame, T, aud = render(kind, st)
    if test:
        for t in test:
            frame(t).convert("RGB").save(f"/tmp/{kind}_{st}_{t}.jpg", quality=85)
        print(T)
        return
    encode(frame, T, aud, f"{OUT}{st}_{CFG[kind]['out']}.mp4")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], [float(x) for x in sys.argv[3:]] or None)
