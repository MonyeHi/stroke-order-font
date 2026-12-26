# StrokeOrder 笔顺字体

字，一笔一笔来 — a Chinese font that writes itself, stroke by stroke.

![StrokeOrder writing 春风又绿江南岸](demo.gif)

Made to help you learn Chinese writing: see the correct stroke order
for any character, follow each stroke as it appears, and practise
writing along. Also handy for teaching, classroom demos, and
Chinese-learning apps.

Unwritten strokes wait as a light ghost. The current stroke appears in
red, in its original outline. Finished strokes turn black. Characters
write one at a time, in order — like watching someone write.

**Try it: https://monyehi.github.io/stroke-order-font/**
Type Chinese in the box and watch it write.

- **9,574 characters** — the full hanzi-writer-data set, up to 33 strokes
- Kaiti-style outlines
- Works in the browser, no install needed

## Use it on your website

Copy `stroke-order.css` and the `fonts/` folder to your site:

```html
<link rel="stylesheet" href="stroke-order.css">
<style>
  .writing { font-family: 'StrokeOrder', sans-serif; }
  .s3    { font-feature-settings: "cv03" 1; }  /* up to stroke 3, current stroke red */
  .ghost { font-feature-settings: "cv99" 1; }  /* not started yet */
</style>
<p class="writing"><span class="s3">学</span> <span class="ghost">永</span></p>
```

That's it. The font ships as 11 segment files under one family name;
the browser downloads only the segments your text actually uses —
everyday text needs just the first one (~760 KB).

Want the writing animation from the demo? See `index.html` in this repo.

## Install on Mac / Windows

Download one file: [`dist/StrokeOrderSans.ttc`](dist/StrokeOrderSans.ttc)

- **macOS** — double-click it, then **Install Font** in Font Book.
- **Windows** — right-click → **Install**.

Note: stroke-by-stroke frames need an app that supports OpenType
features and colour fonts. In a plain text editor you'll see the
complete character. The web version above is the full experience.

## Credits & licence

Stroke outlines, order and medians come from
[Make Me a Hanzi / hanzi-writer-data](https://github.com/chanind/hanzi-writer-data),
used under the [Arphic Public License](ARPHICPL.TXT).
