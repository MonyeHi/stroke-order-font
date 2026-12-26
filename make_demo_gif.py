#!/usr/bin/env python3
"""Regenerate demo.gif exactly as the web demo (index.html) writes:
春风又绿江南岸, one character at a time, unwritten strokes ghosted,
current stroke red in its original outline revealed by a mask swept
along the median (red layer on top of ghost base), finished strokes black.

Timing mirrors index.html at 90% constant pen velocity:
  stroke duration = max(140, median_length / 1.9) / 0.9   ms
  pen lift between strokes = 65 / 0.9 ms
  start delay before each character = 90 / 0.9 ms
No queue speedup: more strokes simply take longer.

Inputs are all in this repo: dist/StrokeOrderSans.ttc (stroke outlines),
assets/medians.js (medians), chars9574.json (stroke counts / char order).
"""
import base64
import json
import math
import re
from pathlib import Path

from fontTools.ttLib import TTCollection
from PIL import Image, ImageChops, ImageDraw

ROOT = Path(__file__).resolve().parent
PHRASE = "春风又绿江南岸"
SPEED = 0.9
GHOST = (196, 204, 216)
RED = (220, 38, 38)
BLACK = (0, 0, 0)
BG = (242, 242, 244)
BOX_FILL = (255, 255, 255)
BOX_LINE = (201, 201, 207)

# Canvas: input-box framing like the demo, 7 characters.
W, H = 784, 176
SS = 3  # supersampling
CELL = 96.0
X0 = (W - CELL * len(PHRASE)) / 2
Y0 = 40.0
MASK_W = 340 / 1024 * CELL  # wide enough to cover full stroke thickness


def load_medians():
    text = (ROOT / "assets/medians.js").read_text()
    b64 = re.search(r'MED_B64="([^"]+)"', text).group(1)
    meta = json.loads((ROOT / "chars9574.json").read_text())
    strokes = meta["strokes"]
    chars_js = meta["chars"]  # same order as CHARS in index.html
    raw = base64.b64decode(b64)
    out, i = {}, 0
    for c in chars_js:
        char_strokes = []
        for _ in range(strokes[c]):
            n = raw[i]; i += 1
            pts = []
            for _ in range(n):
                pts.append((raw[i] * 4, raw[i + 1] * 4 - 128)); i += 2
            char_strokes.append(pts)
        if c in PHRASE:
            out[c] = char_strokes
    assert i == len(raw), (i, len(raw))
    return out


def glyph_polygons():
    """Stroke outlines per character from the TTC segment containing it."""
    ttc = TTCollection(str(ROOT / "dist/StrokeOrderSans.ttc"))
    result = {}
    for font in ttc.fonts:
        cmap = font.getBestCmap()
        glyphs = font["glyf"]
        for c in PHRASE:
            if c in result or ord(c) not in cmap:
                continue
            base = cmap[ord(c)]
            strokes = []
            k = 1
            while f"{base}.k{k}" in glyphs:
                g = glyphs[f"{base}.k{k}"]
                g.recalcBounds(glyphs)
                coords, ends, flags = g.getCoordinates(glyphs)
                polys, start = [], 0
                for end in ends:
                    polys.append(flatten_contour(
                        list(coords[start:end + 1]), list(flags[start:end + 1])))
                    start = end + 1
                strokes.append(polys)
                k += 1
            result[c] = strokes
    assert set(result) == set(PHRASE), result.keys()
    return result


def flatten_contour(pts, flags):
    """Quadratic TrueType contour -> polygon points (glyph space, y up)."""
    # Expand implied on-curve points.
    exp = []
    n = len(pts)
    for i in range(n):
        p, on = pts[i], flags[i] & 1
        exp.append((p, on))
        q, qon = pts[(i + 1) % n], flags[(i + 1) % n] & 1
        if not on and not qon:
            exp.append((((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), 1))
    # Rotate so we start on-curve.
    s = next(i for i, (_, on) in enumerate(exp) if on)
    exp = exp[s:] + exp[:s]
    poly = [exp[0][0]]
    i = 1
    while i < len(exp):
        p, on = exp[i]
        if on:
            poly.append(p); i += 1
        else:
            end = exp[(i + 1) % len(exp)][0]
            start = poly[-1]
            for t in [j / 12 for j in range(1, 13)]:
                poly.append((
                    (1 - t) ** 2 * start[0] + 2 * (1 - t) * t * p[0] + t ** 2 * end[0],
                    (1 - t) ** 2 * start[1] + 2 * (1 - t) * t * p[1] + t ** 2 * end[1],
                ))
            i += 2
    return poly


def to_px(pt, char_idx):
    x = X0 + char_idx * CELL + pt[0] / 1024 * CELL
    y = Y0 + (900 - pt[1]) / 1024 * CELL  # baseline at ascent 900, as in demo
    return (x * SS, y * SS)


def draw_stroke(draw, polys, char_idx, color):
    for poly in polys:
        draw.polygon([to_px(p, char_idx) for p in poly], fill=color)


def partial_polyline(pts, u):
    """Median points up to fraction u of total length (glyph space)."""
    segs = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
    target = sum(segs) * u
    out = [pts[0]]
    for (a, b), seg in zip(zip(pts, pts[1:]), segs):
        if target >= seg:
            out.append(b); target -= seg
        else:
            t = target / seg if seg else 0
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            break
    return out


def render(state, outlines, medians):
    """state: list per char of ('waiting'|'done'|('writing', stroke_idx, u))."""
    img = Image.new("RGB", (W * SS, H * SS), BG)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([8 * SS, 8 * SS, (W - 8) * SS, (H - 8) * SS],
                        radius=12 * SS, fill=BOX_FILL, outline=BOX_LINE, width=SS)
    for idx, ch in enumerate(PHRASE):
        strokes = outlines[ch]
        st = state[idx]
        if st == "waiting":
            for polys in strokes:
                draw_stroke(d, polys, idx, GHOST)
        elif st == "done":
            for polys in strokes:
                draw_stroke(d, polys, idx, BLACK)
        else:
            _, k, u = st
            # Base frame: written black, current + rest ghost.
            for j, polys in enumerate(strokes):
                draw_stroke(d, polys, idx, BLACK if j < k else GHOST)
            if u is None:  # pen lift: mask cleared, base frame only
                continue
            # Animation layer ON TOP of the ghost base: ONLY the current
            # stroke in red, transparent elsewhere, clipped by the median
            # mask. Future ghost / written black live only in the base, so
            # nothing paints over the red stroke and cuts it in half.
            top = Image.new("RGBA", img.size, (0, 0, 0, 0))
            td = ImageDraw.Draw(top)
            draw_stroke(td, strokes[k], idx, RED + (255,))
            mask = Image.new("L", img.size, 0)
            md = ImageDraw.Draw(mask)
            pts = [to_px(p, idx) for p in partial_polyline(medians[ch][k], u)]
            if len(pts) == 1:
                pts = pts * 2
            md.line(pts, fill=255, width=round(MASK_W * SS), joint="curve")
            r = MASK_W * SS / 2
            p = pts[0]  # round cap at start only; butt front at pen tip
            md.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=255)
            top.putalpha(ImageChops.darker(top.getchannel("A"), mask))
            img.paste(top, (0, 0), top)
    return img.resize((W, H), Image.LANCZOS)


def main():
    medians = load_medians()
    outlines = glyph_polygons()
    for ch in PHRASE:
        assert len(outlines[ch]) == len(medians[ch]), ch

    # Timeline events identical to index.html.
    events = []  # (start_ms, end_ms, state_fn)
    t = 0.0
    states = ["waiting"] * len(PHRASE)
    for idx, ch in enumerate(PHRASE):
        start_delay = 90 / SPEED
        events.append((t, t + start_delay, list(states)))
        t += start_delay
        for k, pts in enumerate(medians[ch]):
            length = sum(math.hypot(b[0] - a[0], b[1] - a[1])
                         for a, b in zip(pts, pts[1:]))
            dur = max(140, length / 1.9) / SPEED
            base = list(states)
            events.append((t, t + dur,
                           lambda u, base=base, idx=idx, k=k:
                           base[:idx] + [("writing", k, u)] + base[idx + 1:]))
            t += dur
            if k < len(medians[ch]) - 1:
                lift = 65 / SPEED
                mid = list(states)
                mid[idx] = ("writing", k + 1, None)  # pen lift, mask cleared
                # During pen lift the demo shows base frame for next stroke
                # with mask cleared: written black, rest ghost.
                events.append((t, t + lift, mid))
                t += lift
        states[idx] = "done"
    hold = 1500
    events.append((t, t + hold, list(states)))
    total = t + hold
    print(f"phrase strokes: {[len(medians[c]) for c in PHRASE]}")
    print(f"writing time {t:.0f} ms, total with hold {total:.0f} ms")

    # Sample at 30 fps; GIF durations are centiseconds, so alternate
    # 30/40 ms to average 33.33 ms and keep total timing exact.
    frames, durations = [], []
    frame_t, i = 0.0, 0
    while frame_t < total:
        dur = 30 if i % 3 else 40  # 40,30,30,... avg 33.33
        dur = min(dur, max(10, round((total - frame_t) / 10) * 10))
        for start, end, state in events:
            if start <= frame_t < end:
                if callable(state):
                    u = (frame_t - start) / (end - start)
                    frames.append(render(state(u), outlines, medians))
                else:
                    frames.append(render(state, outlines, medians))
                break
        durations.append(dur)
        frame_t += dur
        i += 1
    print(f"{len(frames)} frames, gif duration {sum(durations)} ms")
    # Shared 32-colour palette: the scene has only a few flat colours
    # plus antialiasing, and this keeps the README GIF small.
    def blend(a, b, t):
        return tuple(round(a[i] * t + b[i] * (1 - t)) for i in range(3))
    colors = [BG, BOX_FILL, BOX_LINE, GHOST, RED, BLACK]
    for base in (GHOST, BLACK, RED, BOX_LINE):
        colors += [blend(base, BOX_FILL, t) for t in (0.25, 0.5, 0.75)]
    colors += [blend(RED, GHOST, 0.5), blend(BLACK, GHOST, 0.5),
               blend(GHOST, BG, 0.5), blend(BOX_LINE, BG, 0.5)]
    palette = Image.new("P", (1, 1))
    palette.putpalette([v for c in colors for v in c]
                       + [0] * (768 - 3 * len(colors)))
    frames = [f.quantize(palette=palette, dither=Image.NONE) for f in frames]
    frames[0].save(ROOT / "demo.gif", save_all=True, append_images=frames[1:],
                   duration=durations, loop=0, optimize=True)
    print("wrote", ROOT / "demo.gif", (ROOT / "demo.gif").stat().st_size, "bytes")


if __name__ == "__main__":
    main()
