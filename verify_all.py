import json, random, base64
from pathlib import Path
import uharfbuzz as hb
OUT=Path.home()/'workspace/stroke-font'
meta=json.load(open(OUT/'full9574-meta.json'))
chars=meta['chars']; strokes=meta['strokes']
assert len(chars)==9574 and len(set(chars))==9574
print('chars',len(chars),'segments',len(meta['segments']),
      'seg chars',[len(s['chars']) for s in meta['segments']],
      'seg glyphs',[s['glyphs'] for s in meta['segments']])
total_woff=0
for s in meta['segments']:
    p=OUT/s['woff2']; total_woff+=p.stat().st_size
    print(s['woff2'],p.stat().st_size)
print('total woff2',total_woff)

# medians decode simulation (same as demo JS)
bin=base64.b64decode((OUT/'medians9574.b64').read_text())
i=0
for c in chars:
    for k in range(strokes[c]):
        n=bin[i]; i+=1+2*n
assert i==len(bin), (i,len(bin))
print('medians bytes',len(bin),'decode ok, chars',len(chars))

from fontTools.ttLib import TTFont
_orders={}
def shape(font_path, text, features):
    if font_path not in _orders:
        _orders[font_path]=TTFont(font_path).getGlyphOrder()
    order=_orders[font_path]
    data=Path(font_path).read_bytes()
    face=hb.Face(data); font=hb.Font(face)
    buf=hb.Buffer(); buf.add_str(text); buf.guess_segment_properties()
    hb.shape(font,buf,features)
    return [order[info.codepoint] for info in buf.glyph_infos]

# sample: first/last of each segment + extremes + random 200
sample=set()
for s in meta['segments']:
    sample.add(s['chars'][0]); sample.add(s['chars'][-1])
sample.update(['鱻','籲','永','学','国','鬱','爨'])
random.seed(42); sample.update(random.sample(chars,200))
seg_of={}
for idx,s in enumerate(meta['segments']):
    for c in s['chars']: seg_of[c]=idx
checks=0; errors=[]
for c in sorted(sample):
    seg=meta['segments'][seg_of[c]]; fp=OUT/seg['ttf']  # harfbuzz cannot read woff2; ttf is same build
    base=f'uni{ord(c):04X}'; n=strokes[c]
    cases=[({},base),( {'cv99':True},base+'.s0'),
           ({'cv01':True},base+'.s1'),
           ({f'cv{n:02d}':True},base+f'.s{n}'),
           ({'cv41':True},base+'.w1'),
           ({f'cv{40+n:02d}':True},base+f'.w{n}')]
    for feats,exp in cases:
        got=shape(fp,c,feats); checks+=1
        if got!=[exp]: errors.append((c,n,feats,exp,got))
print(f'shaping sample {len(sample)} chars, {checks} checks, errors {len(errors)}')
for e in errors[:10]: print(e)
assert not errors
print('ALL OK')
