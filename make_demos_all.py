import json, re, base64
from pathlib import Path
OUT=Path.home()/'workspace/stroke-font'
meta=json.load(open(OUT/'full9574-meta.json'))
assert len(meta['chars'])==9574
plain=(OUT/'plain.html').read_text()

faces=[]
for seg in meta['segments']:
    b64=base64.b64encode((OUT/seg['woff2']).read_bytes()).decode()
    ur=','.join(f'U+{ord(c):04X}' for c in seg['chars'])
    faces.append("@font-face{font-family:'StrokeOrder';src:url(data:font/woff2;base64,"+b64+") format('woff2');unicode-range:"+ur+"}")
# replace all consecutive @font-face rules (3500 build had 4)
html=re.sub(r"(@font-face\{[^}]*\}\n?)+", '\n'.join(faces)+'\n', plain, count=1)
assert html.count('@font-face')==len(meta['segments']), html.count('@font-face')
html=re.sub(r'const STROKES=\{.*?\};', 'const STROKES='+json.dumps(meta['strokes'],ensure_ascii=False)+';', html, count=1, flags=re.S)
html=re.sub(r'const CHARS=".*?";', 'const CHARS='+json.dumps(meta['chars'],ensure_ascii=False)+';', html, count=1, flags=re.S)
html=re.sub(r'const MED_B64=".*?";', 'const MED_B64="'+(OUT/'medians9574.b64').read_text()+'";', html, count=1, flags=re.S)
# w base-frame offset 30 -> 40 (max 33 strokes: s=cv01-33, w=cv41-73, ghost=cv99)
html=html.replace("feat('cv'+String(30+t.stroke).padStart(2,'0'))",
                  "feat('cv'+String(40+t.stroke).padStart(2,'0'))")
assert '40+t.stroke' in html and '30+t.stroke' not in html
html=html.replace('收录 3500 常用字，表外字直接显示。','收录全量 9574 字，表外字直接显示。')
html=html.replace('>中国人学习永</textarea>','>中国人学习永鱻</textarea>')
(OUT/'plain.html').write_text(html)
print('plain.html',len(html))

print('particle skipped per Monye')
