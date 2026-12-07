"""Back in the Day, part 2 (history round 2) renderer.  usage: r_hist2.py ST [test times...]"""
import importlib.util
from s2_common import *

HD = "/home/claude/hist/"
_sp = importlib.util.spec_from_file_location("st2", HD + "stories2.py"); _m = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(_m)
S2 = _m.S2
CRED = json.load(open(HD + "h2_credits.json"))
BOX_W, BOX_H, BOX_Y = 980, 1030, 380
DARKRED = (165, 30, 40)


def h2timing(st, parts):
    src = f"{HD}h2seg/{st}.mp3"
    dst = f"{AUD}h2_{st}.wav"
    starts, total = tighten(src, dst)
    return align(starts, total, [len(p) + 6 for p in parts]), total, dst


def cover(im, w, h):
    s = max(w / im.size[0], h / im.size[1])
    return im.resize((int(im.size[0] * s + 0.5), int(im.size[1] * s + 0.5)), Image.LANCZOS)


class AIClip:
    def __init__(self, path):
        probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                                "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip().split(",")
        w, h = int(probe[0]), int(probe[1])
        import re
        cd = subprocess.run(["ffmpeg", "-v", "info", "-i", path, "-vf", "cropdetect=24:2:0", "-f", "null", "-"],
                            capture_output=True, text=True).stderr
        m = re.findall(r"crop=(\d+):(\d+):(\d+):(\d+)", cd)
        cw, ch, cx, cy = map(int, m[-1]) if m else (w, h, 0, 0)
        cw -= 8; ch -= 8; cx += 4; cy += 4
        w, h = cw - cw % 2, ch - ch % 2
        p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"crop={w}:{h}:{cx}:{cy},fps=30", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                           capture_output=True, check=True).stdout
        n = len(p) // (w * h * 3)
        arr = np.frombuffer(p, np.uint8)[: n * w * h * 3].reshape(n, h, w, 3)
        self.frames = [cover(Image.fromarray(a), BOX_W, BOX_H) for a in arr]

    def at(self, k):
        return self.frames[max(0, min(len(self.frames) - 1, k))]


def render(st):
    name, ss = S2[st]
    parts = [f"{name}, back in the day, part two!"] + [x[2] for x in ss] + ["VennMaps. Order your print on Etsy today."]
    s, total, wav = h2timing(st, parts)
    T_END = s[4] - 0.1
    T_TOTAL = total + 1.0
    photos = [cover(Image.open(f"{HD}h2photos/{st}_{i}.jpg").convert("RGB"), BOX_W, BOX_H) for i in range(3)]
    ai = AIClip(f"{HD}h2ai/{st}_ai.mp4") if os.path.exists(f"{HD}h2ai/{st}_ai.mp4") else None
    end = Endcard(vintage_end(st), "Get your print today", "VennMaps on Etsy", "12x18 & 24x36 · Free US shipping")
    win = [(0, s[2]), (s[2] - 0.35, s[3]), (s[3] - 0.35, T_END + 0.6)]
    moves = [(1.0, 1.12, 0.0, 0.0), (1.12, 1.0, 0.02, -0.02), (1.0, 1.12, -0.02, 0.02)]
    t_ai0 = max(0.0, s[1] - 0.8)

    def photo_img(i, t):
        if i == 0 and ai is not None:
            im = ai.at(int((t - t_ai0) * FPS)) if t >= t_ai0 else ai.at(0)
        else:
            im = photos[i]
            a, b = win[i]
            u = min(1, max(0, (t - a) / max(b - a, 0.1)))
            z0, z1, dx, dy = moves[i]
            z = z0 + (z1 - z0) * u
            cw, ch = im.size[0] / z, im.size[1] / z
            cx = im.size[0] / 2 + dx * u * im.size[0]; cy = im.size[1] / 2 + dy * u * im.size[1]
            x0 = min(max(cx - cw / 2, 0), im.size[0] - cw); y0 = min(max(cy - ch / 2, 0), im.size[1] - ch)
            sc = BOX_W / cw
            im = im.resize((int(im.size[0] * sc + 0.5), int(im.size[1] * sc + 0.5)), Image.BILINEAR, box=None) if False else \
                im.resize((max(BOX_W, int(cw * sc)), max(BOX_H, int(ch * sc))), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))
        w, h = im.size
        return im.crop(((w - BOX_W) // 2, (h - BOX_H) // 2, (w - BOX_W) // 2 + BOX_W, (h - BOX_H) // 2 + BOX_H))

    def frame(t):
        if t >= T_END + 0.85 and end.final is not None:
            return end.final
        img = Image.new("RGBA", (W, H), CREAM + (255,))
        tc(img, 70, name.upper(), "B", 84, INK, ramp(t, 0, 0.3), letter=2)
        tc(img, 180, "back in the day · part two", "R", 62, INK, ramp(t, 0.2, 0.5))
        for i in range(3):
            a, b = win[i]
            if a - 0.01 <= t < b:
                al = ramp(t, a, a + 0.35) if i else 1.0
                put(img, photo_img(i, t).convert("RGBA"), (W - BOX_W) // 2, BOX_Y, al)
                k = f"{st}_{i}"
                if k in CRED and not (i == 0 and ai is not None):
                    tc(img, BOX_Y + BOX_H + 6, CRED[k], "I", 24, (120, 110, 95), al)
                elif k in CRED:
                    tc(img, BOX_Y + BOX_H + 6, CRED[k] + " · animated", "I", 24, (120, 110, 95), al)
        for i in range(3):
            ts = s[i + 1]
            te = s[i + 2] if i < 2 else T_END
            if ts - 0.15 <= t < te - 0.05:
                a = ramp(t, ts - 0.15, ts + 0.15) * (1 - ramp(t, te - 0.3, te - 0.08))
                lab, cap = ss[i][0], ss[i][1]
                tc(img, BOX_Y + BOX_H + 40, lab, "B", 104, DARKRED, a, letter=2)
                for j, line in enumerate(wrap(cap, "R", 50, 940)[:2]):
                    tc(img, BOX_Y + BOX_H + 185 + j * 62, line, "R", 50, INK, a)
        brand(img)
        return end.draw(img, t, T_END)
    return frame, T_TOTAL, [(wav, 0, 0, None)]


def main(st, test=None):
    frame, T, aud = render(st)
    if test:
        for t in test:
            frame(t).convert("RGB").save(f"/tmp/h2_{st}_{t}.jpg", quality=85)
        print(T)
        return
    encode(frame, T, aud, f"{OUT}{st}_back_in_the_day_2.mp4")


if __name__ == "__main__":
    main(sys.argv[1], [float(x) for x in sys.argv[2:]] or None)
