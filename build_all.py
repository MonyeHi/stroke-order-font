import json, re, base64
from pathlib import Path
from collections import Counter
SRC=Path('/tmp/hwd/package'); OUT=Path.home()/'workspace/stroke-font'
score=Counter()
for line in open('/tmp/jieba_dict.txt',encoding='utf-8'):
    p=line.split()
    if len(p)>=2:
        for c in p[0]:
            if '\u4e00'<=c<='\u9fff': score[c]+=int(p[1])
# all 9574 chars with stroke data: jieba-frequency order first
# (first segment covers most everyday text), rest by codepoint
allchars=sorted(f.stem for f in SRC.glob('*.json') if len(f.stem)==1)
chars=[]; data={}
for c,_ in score.most_common():
    if c in allchars and c not in data:
        d=json.load(open(SRC/f'{c}.json'))
        if d.get('strokes'): chars.append(c); data[c]=d
for c in allchars:
    if c not in data:
        d=json.load(open(SRC/f'{c}.json'))
        if d.get('strokes'): chars.append(c); data[c]=d
N=len(chars)
assert N==9574, N
old=json.load(open(OUT/'full-meta.json'))
print('first3500 same order as 3500 build:', ''.join(chars[:3500])==old['chars'])
strokes={c:len(data[c]['strokes']) for c in chars}
maxk=max(strokes.values()); print(N,'max strokes',maxk,'total strokes',sum(strokes.values()))
json.dump({'chars':chars,'strokes':strokes},open(OUT/'chars9574.json','w'),ensure_ascii=False,indent=1)
# medians packed same format as plain.html
buf=bytearray()
for c in chars:
    for pts in data[c]['medians']:
        buf.append(min(len(pts),255))
        for x,y in pts[:255]:
            buf.append(max(0,min(255,round(x/4)))); buf.append(max(0,min(255,round((y+128)/4))))
(OUT/'medians9574.b64').write_text(base64.b64encode(bytes(buf)).decode())
print('medians bytes',len(buf))

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphComponent
from cu2qu.pens import Cu2QuPen

def parse_path(path):
    toks=re.findall(r'[MLQCZ]|-?\d+(?:\.\d+)?',path)
    raw=TTGlyphPen(None); pen=Cu2QuPen(raw,1.0,reverse_direction=False); i=0; cmd=None
    def nums(n):
        nonlocal i; v=[float(toks[i+j]) for j in range(n)]; i+=n; return v
    while i<len(toks):
        if toks[i].isalpha(): cmd=toks[i]; i+=1
        if cmd=='M': x,y=nums(2); pen.moveTo((x,y)); cmd='L'
        elif cmd=='L': x,y=nums(2); pen.lineTo((x,y))
        elif cmd=='Q': x1,y1,x,y=nums(4); pen.qCurveTo((x1,y1),(x,y))
        elif cmd=='C': x1,y1,x2,y2,x,y=nums(6); pen.curveTo((x1,y1),(x2,y2),(x,y))
        elif cmd=='Z': pen.closePath()
        else: raise ValueError(cmd)
    return raw.glyph()

def composite(names):
    g=Glyph(); g.numberOfContours=-1; g.components=[]
    for n in names:
        comp=GlyphComponent(); comp.glyphName=n; comp.x=0; comp.y=0; comp.flags=0x2|0x4|0x400
        g.components.append(comp)
    return g

# split into 2 segments balanced by glyph estimate (2 + 3*strokes per char)
total=sum(2+4*strokes[c] for c in chars); segments=[]; cur=[]; acc=0
for c in chars:
    cur.append(c); acc+=2+4*strokes[c]
    if acc>=total/11 and len(segments)<10: segments.append(cur); cur=[]; acc=0
segments.append(cur)
print('segments',[len(s) for s in segments])

def build(seg,idx):
    glyphs={}; order=['.notdef']; cmap={}
    pen=TTGlyphPen(None); pen.moveTo((100,0)); pen.lineTo((900,0)); pen.lineTo((900,800)); pen.lineTo((100,800)); pen.closePath()
    glyphs['.notdef']=pen.glyph()
    for c in seg:
        base=f'uni{ord(c):04X}'; cmap[ord(c)]=base
        snames=[]
        for k,s in enumerate(data[c]['strokes'],1):
            n=f'{base}.k{k}'; glyphs[n]=parse_path(s); order.append(n); snames.append(n)
        glyphs[f'{base}.s0']=composite(snames); order.append(f'{base}.s0')
        for k in range(1,len(snames)+1):
            glyphs[f'{base}.s{k}']=composite(snames[:k]); order.append(f'{base}.s{k}')
        for k in range(1,len(snames)+1):
            glyphs[f'{base}.w{k}']=composite(snames); order.append(f'{base}.w{k}')
        for k in range(2,len(snames)+1):
            glyphs[f'{base}.g{k}']=composite(snames[k-1:]); order.append(f'{base}.g{k}')
        glyphs[base]=composite(snames); order.append(base)
    print('seg',idx,'glyphs',len(order)); assert len(order)<65535
    fb=FontBuilder(1024,isTTF=True)
    fb.setupGlyphOrder(order); fb.setupCharacterMap(cmap); fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics({n:(1024,getattr(glyphs[n],'xMin',0)) for n in order})
    fb.setupHorizontalHeader(ascent=900,descent=-124)
    fb.setupNameTable({'familyName':'StrokeOrder Sans','styleName':'Regular',
      'uniqueFontIdentifier':f'StrokeOrderSans-9574-seg{idx}-1.0','fullName':'StrokeOrder Sans Regular',
      'psName':'StrokeOrderSans-Regular','version':'Version 1.0',
      'copyright':'Stroke data: Make Me a Hanzi / hanzi-writer-data, Arphic Public License.',
      'licenseDescription':'Arphic Public License (stroke data); see ARPHICPL.TXT'})
    fb.setupOS2(sTypoAscender=900,sTypoDescender=-124,usWinAscent=900,usWinDescent=124)
    fb.setupPost()
    # cv01-cv33 = s frame (current stroke red), cv41-cv73 = w base frame, cv99 = ghost
    fea=[]
    for k in range(1,maxk+1):
        fea.append(f'feature cv{k:02d} {{')
        for c in seg:
            if k<=strokes[c]: fea.append(f'  sub uni{ord(c):04X} by uni{ord(c):04X}.s{k};')
        fea.append(f'}} cv{k:02d};')
    for k in range(1,maxk+1):
        fea.append(f'feature cv{40+k:02d} {{')
        for c in seg:
            if k<=strokes[c]: fea.append(f'  sub uni{ord(c):04X} by uni{ord(c):04X}.w{k};')
        fea.append(f'}} cv{40+k:02d};')
    fea.append('feature cv99 {')
    for c in seg: fea.append(f'  sub uni{ord(c):04X} by uni{ord(c):04X}.s0;')
    fea.append('} cv99;')
    fb.addOpenTypeFeatures('\n'.join(fea))
    font=fb.font
    from fontTools.ttLib.tables.C_O_L_R_ import table_C_O_L_R_, LayerRecord
    from fontTools.ttLib.tables.C_P_A_L_ import table_C_P_A_L_, Color
    colr=table_C_O_L_R_(); colr.version=0; colr.ColorLayers={}
    def add(name,layers): colr.ColorLayers[name]=[LayerRecord(gn,ci) for gn,ci in layers]
    for c in seg:
        base=f'uni{ord(c):04X}'; n=strokes[c]
        add(f'{base}.s0',[(f'{base}.k{j}',2) for j in range(1,n+1)])
        for k in range(1,n+1):
            ghost=f'{base}.s0' if k==1 else f'{base}.g{k}'
            layers=[(ghost,2)]
            if k>1: layers.append((f'{base}.s{k-1}',0))
            add(f'{base}.w{k}',layers)
            layers=[]
            if k<n: layers.append((f'{base}.g{k+1}',2))
            if k>1: layers.append((f'{base}.s{k-1}',0))
            layers.append((f'{base}.k{k}',1))
            add(f'{base}.s{k}',layers)
        add(base,[(f'{base}.s{n-1}',0),(f'{base}.k{n}',0)] if n>1 else [(f'{base}.k1',0)])
    font['COLR']=colr
    cpal=table_C_P_A_L_(); cpal.version=0; cpal.numPaletteEntries=3
    cpal.palettes=[[Color(0,0,0,255),Color(red=220,green=38,blue=38,alpha=255),Color(red=196,green=204,blue=216,alpha=255)]]
    font['CPAL']=cpal
    ttf=OUT/f'StrokeOrderSansFull-{idx}.ttf'; woff=OUT/f'StrokeOrderSansFull-{idx}.woff2'
    font.save(ttf); font.flavor='woff2'; font.save(woff)
    print('saved',ttf.name,ttf.stat().st_size,woff.name,woff.stat().st_size)
    return {'chars':''.join(seg),'glyphs':len(order),'woff2':woff.name,'ttf':ttf.name}

meta=[build(s,i+1) for i,s in enumerate(segments)]
json.dump({'chars':''.join(chars),'strokes':strokes,'segments':meta,'maxk':maxk},
          open(OUT/'full9574-meta.json','w'),ensure_ascii=False)
print('done')
