# StrokeOrder — Chinese stroke-order font 笔顺字体

A font that writes Chinese characters stroke by stroke. Unwritten strokes
show as a light ghost, the stroke being written appears in red in its
original outline, finished strokes turn black. Characters write one at a
time, in input order.

**Live demo: https://monyehi.github.io/stroke-order-font/** — a plain
input box; type Chinese and watch it write itself.

![proof](proof.png)

- **9,574 characters** (all of hanzi-writer-data), 112,617 strokes, max 33 strokes （鱻）
- Kaiti-style outlines (Arphic PL KaitiM GB / UKai heritage)
- Stroke frames are real glyphs: GSUB `cv01`–`cv33` = frame at stroke *n*
  (current stroke red), `cv41`–`cv73` = base frame (written black, rest
  ghost), `cv99` = fully ghosted, no feature = complete character.
  Colour via COLR v0 + CPAL; without COLR support it degrades to black
  stroke-by-stroke reveal.

## Why 11 font files?

A normal font has one glyph per character and installs as one file. This
font has a frame glyph per stroke per character — about 460,000 glyphs —
and OpenType caps a font at 65,535 glyphs. So it is split into 11
segments. On the web that costs the user nothing (see below); for system
install there is a single `.ttc` bundle.

## Install guide

### Web (recommended — users download nothing)

Copy `stroke-order.css` and the `fonts/` folder to your site, then:

```html
<link rel="stylesheet" href="stroke-order.css">
<style>
  .writing { font-family: 'StrokeOrder', sans-serif; }
  /* show a character up to stroke 3, current stroke red: */
  .s3 { font-feature-settings: "cv03" 1; }
  /* fully ghosted (0 strokes): */
  .ghost { font-feature-settings: "cv99" 1; }
</style>
<p class="writing"><span class="s3">学</span> <span class="ghost">永</span></p>
```

The CSS declares all 11 segments under one family name, each with a
`unicode-range`. The browser picks the right segment per character and
downloads **only the segments your text uses** — everyday text mostly
needs segment 1 (~760 KB); the full set is 8.3 MB and is never fetched
whole unless the text really spans it. Segments are ordered by character
frequency, so segment 1 covers the most common characters.

To animate like the demo (current stroke revealed progressively along its
median, original outline shape), see `index.html` — it overlays the red
frame glyph under an SVG mask swept along the stroke median
(`assets/medians.js`), over the ghost base frame, both in one SVG
coordinate system so they cannot drift apart.

### macOS / Windows system install

Download **one file**: [`dist/StrokeOrderSans.ttc`](dist/StrokeOrderSans.ttc)
(46 MB, a TrueType Collection bundling all 11 segments).

- **macOS**: double-click the `.ttc`, then **Install Font** in Font Book.
- **Windows**: right-click → **Install** (or drag into Settings → Fonts).

Notes, honestly: system font fallback across the 11 same-family faces
depends on the app (CoreText/DirectWrite usually pick the face containing
the glyph, but not every app cascades). Stroke frames need an app that
lets you set OpenType features (`cv03` etc.) and COLR colour — most
design tools qualify, plain text editors generally show the complete
character. The web route above is the supported experience; the `.ttc`
is provided for experimentation.

## Data and licence

Stroke outlines, stroke order and medians: **Make Me a Hanzi /
hanzi-writer-data 2.0.1**, used under the **Arphic Public License**
(see [ARPHICPL.TXT](ARPHICPL.TXT)), derived from Arphic PL KaitiM GB /
UKai. Character ordering by jieba-derived character frequency
(approximate, not an official frequency table). Stroke order is the data
source's; it has not been checked character-by-character against
GF 0023-2020.

## Build

`build_all.py` builds the 11 segments, `verify_all.py` checks shaping
(HarfBuzz: sampled characters × frames, 0 errors), `make_demos_all.py`
regenerates the self-contained demo. The Pages demo (`index.html` +
`stroke-order.css` + `fonts/` + `assets/medians.js`) is the external-file
version of that demo: ~140 KB HTML, fonts fetched per segment on demand.
