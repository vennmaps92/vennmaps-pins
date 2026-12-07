"""Weird Town Names, part 2 renderer.  usage: r_names2.py ST [test times...]"""
import importlib.util
from s2_common import *

_sp = importlib.util.spec_from_file_location("towns2", P + "towns2.py"); _m = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(_m)
TOWNS_ALL = _m.T
TPX = json.load(open(P + "town2_px.json"))


def render(st):
    name = NAMES[st]
    parts = [f"{name} has even more weird town names!"]
    for i, (n_, f_, sp_) in enumerate(TOWNS_ALL[st]):
        parts += [("And " if i == 3 else "") + (sp_ or n_) + ".", f_ + "."]
    parts.append("Which one's your favorite?")
    s, total, WAV = timing("names2", st, parts)
    TW = [(n, s[1 + 2 * i], s[2 + 2 * i], f) for i, (n, f, sp) in enumerate(TOWNS_ALL[st])]
    T_FAV = s[9]
    T_END = total + 0.25
    T_TAG = total + 0.4
    T_TOTAL = T_TAG + TAG_LEN + 0.6
    base = np.asarray(Image.open(f"{DATA}states/{st}/base_counties.png").convert("RGB")).copy()
    mv = MapView(base, 330)
    BW, BH = mv.BW, mv.BH
    pos = {n: TPX[st][n] for n, *_ in TW}
    end = Endcard(vintage_end(st), "Every county & town", "VennMaps on Etsy", "12x18 & 24x36 · Free US shipping")
    full = (1.0, (BW / 2, BH / 2))

    def active(t):
        cur = None
        for i, tw in enumerate(TW):
            if t >= tw[1] - 0.15:
                cur = i
        return cur

    def target(i):
        return full if i is None else (1.2, tuple(pos[TW[i][0]]))

    def view(t):
        i = active(t)
        if t >= T_FAV:
            zp, cp = target(len(TW) - 1)
            zc, cc = full
            u = ease((t - T_FAV) / 0.8)
        elif i is None:
            (zp, cp), (zc, cc), u = full, full, 1
        else:
            zp, cp = target(i - 1) if i > 0 else full
            zc, cc = target(i)
            u = ease((t - (TW[i][1] - 0.15)) / 0.7)
        z = zp + (zc - zp) * u
        mv.set(z, (cp[0] + (cc[0] - cp[0]) * u, cp[1] + (cc[1] - cp[1]) * u))

    head1 = "MORE OF " + poss(name)
    clipmask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(clipmask).rectangle([mv.mx, mv.my, mv.mx + mv.mw, mv.my + mv.mh], fill=255)
    clip_np = np.asarray(clipmask)

    def frame(t):
        if t >= T_END + 0.85 and end.final is not None:
            return end.final
        img = Image.new("RGBA", (W, H), CREAM + (255,))
        view(t)
        rr = mv.crop()
        img.paste(mv.render(base[rr[1]:rr[3], rr[0]:rr[2]], rr), (mv.mx, mv.my))
        lab = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lab)
        cur = active(t)
        for i, (nm, ts, tf, fact) in enumerate(TW):
            if t < ts - 0.15:
                continue
            x, y = mv.to_screen(pos[nm])
            k = (t - (ts - 0.15)) / 0.45
            dropy = (1 - ease_out(min(k, 1))) * 160
            on = (i == cur) or t >= T_FAV
            pin(d, x, y - dropy, 1.4 if on else 1.0, RED if on else (150, 120, 100))
            a = min(1, max(0, k))
            sp = sprite(nm, "B", 42, INK if on else (120, 105, 85), 0, 4)
            lx = x + 24 if x + 24 + sp.size[0] < mv.mx + mv.mw - 4 else x - 24 - sp.size[0]
            put(lab, sp, lx, y - 58, a)
        la = np.asarray(lab.getchannel("A"))
        lab.putalpha(Image.fromarray(np.minimum(la, clip_np)))
        img.alpha_composite(lab)
        tc(img, 150, head1, "B", 78, INK, ramp(t, 0, 0.4), letter=2)
        tc(img, 250, "WEIRD TOWN NAMES", "B", 88, RED, ramp(t, 0.3, 0.7), letter=3)
        y = mv.cap_y
        if cur is not None and t < T_FAV:
            nm, ts, tf, fact = TW[cur]
            tc(img, y, nm.upper(), "B", 100, RED, ramp(t, ts - 0.15, ts + 0.2), letter=4)
            fa = ramp(t, tf - 0.2, tf + 0.2)
            for j, line in enumerate(wrap(fact, "I", 52, 980)[:3]):
                tc(img, y + 130 + j * 64, line, "I", 52, INK, fa)
        elif cur is None:
            tc(img, y + 40, "4 more real places, 1 state", "I", 58, INK, ramp(t, 0.8, 1.2))
        else:
            a = ramp(t, T_FAV, T_FAV + 0.3)
            tc(img, y + 30, "Which one's", "B", 84, INK, a)
            tc(img, y + 130, "your favorite?", "B", 84, INK, a)
        brand(img)
        return end.draw(img, t, T_END)
    return frame, T_TOTAL, [(WAV, 0, 0, None), (TAG, T_TAG, 0, None)]


def main(st, test=None):
    frame, T, aud = render(st)
    if test:
        for t in test:
            frame(t).convert("RGB").save(f"/tmp/n2_{st}_{t}.jpg", quality=85)
        print(T)
        return
    encode(frame, T, aud, f"{OUT}{st}_weird_town_names_2.mp4")


if __name__ == "__main__":
    main(sys.argv[1], [float(x) for x in sys.argv[2:]] or None)
