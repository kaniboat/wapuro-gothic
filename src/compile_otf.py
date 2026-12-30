import gzip
import json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from fontTools.fontBuilder import FontBuilder
from fontTools.misc.psCharStrings import T2CharString
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString

STYLES=[('', '',1,1),('TateBaikaku','縦倍角',1,2),('YokoBaikaku','横倍角',2,1)]


def features(data):
    text=''.join(f'languagesystem {tag} dflt;\n' for tag in ['DFLT','kana','hani','latn','grek','cyrl'])
    if data['ccmp']:
        text+='feature ccmp {\n'
        for s,g in data['ccmp'].items():
            text+='sub '+' '.join(data['cmap'][c] for c in s)+' by '+g+';\n'
        text+='} ccmp;\n'
    if data['vert']:
        text+='lookup Vertical {\n'
        for g,v in data['vert'].items():
            text+=f'sub {g} by {v};\n'
        text+='} Vertical;\n'
        for tag in ['vert','vrt2']:
            text+=f'feature {tag} {{ lookup Vertical; }} {tag};\n'
    return text


def charstring(rings,width,sx,sy):
    prog=[width]
    x=y=0
    for ring in rings:
        for i,(a,b) in enumerate(ring):
            u,v=a*sx,b*sy
            prog.extend([u-x,v-y])
            if i==0:
                prog.append('rmoveto')
            elif i%23==0 or i==len(ring)-1:
                prog.append('rlineto')
            x,y=u,v
    prog.append('endchar')
    cs=T2CharString(program=prog)
    cs.compile()
    return cs


def truetype_glyph(rings, sx, sy):
    pen = TTGlyphPen(None)
    for ring in rings:
        # TrueType expects the opposite winding to CFF. Keep the same start point.
        x, y = ring[0]
        pen.moveTo((x*sx, y*sy))
        for x, y in ring[:0:-1]:
            pen.lineTo((x*sx, y*sy))
        pen.closePath()
    return pen.glyph()


def compile_one(prefix,style,trial=False,ttf=False):
    suffix,ja,sx,sy=style
    data=json.loads(Path(prefix+'.json').read_text('utf8'))
    if trial:
        suffix='Trial'+data['weight']
        ja='試作 '+data['weight']
    en=('Wapuro Gothic '+suffix).rstrip()
    family=dict(en=en,ja=('ワープロゴシック '+ja).rstrip())
    ps='WapuroGothic-'+(suffix or 'Regular')
    n=data['size']
    upm=n*40
    asc=(round(.88*n)*38+n//2)*sy
    desc=asc-upm*sy
    hb,vb,vo,cs={},{},{},{}
    bounds=[]
    win_top,win_bottom=asc,desc
    H,V=[],[]
    for line in gzip.open(prefix+'.paths.gz'):
        g,width,rings=json.loads(line)
        aw=width*40*sx
        ah=upm*sy
        if g in ['uni3031','uni3032','uni2E3A.vert','uni2E3B.vert']:
            ah*=3 if g=='uni2E3B.vert' else 2
        origin=asc+(ah-upm*sy)//2
        cs[g]=truetype_glyph(rings,sx,sy) if ttf else charstring(rings,aw,sx,sy)
        left=0
        # In glyf fonts the vertical origin is yMax + top side bearing.
        top=origin if ttf else 0
        if rings:
            xs,ys=zip(*(pt for ring in rings for pt in ring))
            left,bottom,right,high=min(xs)*sx,min(ys)*sy,max(xs)*sx,max(ys)*sy
            bounds.append((left,bottom,right,high))
            # Multi-em vertical punctuation must not set legacy GDI line spacing.
            if ah==upm*sy:
                win_top=max(win_top,high)
                win_bottom=min(win_bottom,bottom)
            top=origin-high
            H.append((left,aw-right,right))
            V.append((top,ah-origin+bottom,origin-bottom))
        hb[g]=(aw,left)
        vb[g]=(ah,top)
        vo[g]=origin
    bbox=[op(seq) for op,seq in zip([min,min,max,max],zip(*bounds))]
    fb=FontBuilder(upm,isTTF=ttf)
    f=fb.font
    f.recalcBBoxes=False
    f.recalcTimestamp=False
    head=f['head']
    head.created=head.modified=3849984000
    head.xMin,head.yMin,head.xMax,head.yMax=bbox
    head.fontRevision=1.2
    head.flags=3
    fb.setupGlyphOrder(list(cs))
    fb.setupCharacterMap({ord(c):g for c,g in data['cmap'].items()})
    fb.setupHorizontalMetrics(hb)
    fb.setupVerticalMetrics(vb)
    if not ttf:
        fb.setupVerticalOrigins(vo,asc)
    left,right,ext=zip(*H)
    fb.setupHorizontalHeader(ascent=asc,descent=desc,advanceWidthMax=max(a for a,b in hb.values()),
                             minLeftSideBearing=min(left),minRightSideBearing=min(right),xMaxExtent=max(ext))
    top,bottom,ext=zip(*V)
    fb.setupVerticalHeader(ascent=upm*sx//2,descent=-upm*sx//2,advanceHeightMax=max(a for a,b in vb.values()),
                           minTopSideBearing=min(top),minBottomSideBearing=min(bottom),yMaxExtent=max(ext),
                           caretSlopeRise=0,caretSlopeRun=1)
    fb.setupNameTable({0:data['copyright'],1:family,2:'Regular',3:'1.200;WPGT;'+ps,4:family,
                       5:'Version 1.200',6:ps,7:'Noto is a trademark of Google Inc.',13:'This Font Software is licensed under the SIL Open Font License, Version 1.1.',
                       14:'https://openfontlicense.org/',16:family,17:'Regular'})
    fb.setupOS2(version=4,sTypoAscender=asc,sTypoDescender=desc,sTypoLineGap=0,
                usWinAscent=win_top,usWinDescent=-win_bottom,
                fsSelection=0xc0,fsType=0,usWeightClass=400,usWidthClass={1:5,2:9}[sx] if sy==1 else 1,
                ulCodePageRange1=1|(1<<2)|(1<<3)|(1<<17),ulCodePageRange2=0,
                sxHeight=round(n*.54)*38*sy,sCapHeight=round(n*.73)*38*sy,
                achVendID='WPGT',usBreakChar=32)
    fb.setupPost(underlinePosition=-round(upm*.09)*sy,underlineThickness=38*sy)
    if ttf:
        fb.setupGlyf(cs)
        f['maxp'].recalc(f)
    else:
        fb.setupCFF(ps,dict(FullName=en,FamilyName=en,Weight='Regular',version='1.200',
                            Notice=data['copyright'].replace('©','(c)'),FontBBox=bbox),cs,{})
    addOpenTypeFeaturesFromString(f,features(data))
    out=Path('prototypes' if trial else 'release')/(ps+('.ttf' if ttf else '.otf'))
    fb.save(out)
    print(out,len(cs),bbox,flush=True)
    return out


def compile_all(prefix):
    with ProcessPoolExecutor(max_workers=3) as pool:
        jobs=[pool.submit(compile_one, prefix, style, ttf=ttf)
              for ttf in (False, True) for style in STYLES]
        return [job.result() for job in jobs]

if __name__=='__main__':
    compile_all('work/bitmap')
