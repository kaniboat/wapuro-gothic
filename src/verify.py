import csv
import gzip
import json
import hashlib
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import freetype as ft
from fontTools.ttLib import TTFont
from shapely import MultiLineString
import uharfbuzz as hb
from charset import jis,codes
from compile_otf import STYLES
from path import collinear

BLANK={0x20,0xa0,0x115f,0x1160,0x2002,0x2003,0x3000,0x3164,0xffa0}

def shape(font,text,direction):
    b=hb.Buffer()
    b.add_str(text)
    if text=='\u00ad':
        b.flags=hb.BufferFlags.PRESERVE_DEFAULT_IGNORABLES
    b.guess_segment_properties()
    b.language='ja'
    b.direction=direction
    hb.shape(font,b)
    return [i.codepoint for i in b.glyph_infos]


def save(name,header,rows):
    with open('reports/'+name+'.tsv','w',encoding='utf-8-sig',newline='') as out:
        w=csv.writer(out,delimiter='\t',lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def verify_one(style, ext):
    en,ja,sx,sy=style
    path=Path('release/WapuroGothic-'+(en or 'Regular')+'.'+ext)
    ttf=ext=='ttf'
    inventory_source=not en and not ttf
    data=json.loads(Path('work/bitmap.json').read_text('utf8'))
    src=TTFont(data['input'].format(weight=data['weight'])).getBestCmap()
    mc=TTFont('inputs/wapuro-mincho.ttf').getBestCmap()
    f=TTFont(path,checkChecksums=2)
    face=ft.Face(str(path))
    font=hb.Font(hb.Face(path.read_bytes()))
    if ttf:
        assert {'glyf','loca'} <= set(f.keys()) and 'CFF ' not in f
        otf_path=path.with_suffix('.otf')
        reference=hb.Font(hb.Face(otf_path.read_bytes()))
        with TTFont(otf_path) as other:
            for tag in ['cmap','GSUB','hmtx','name','OS/2','hhea','vhea']:
                assert f.reader[tag]==other.reader[tag], (path,tag)
    else:
        assert 'CFF ' in f and 'glyf' not in f
    cmap=f.getBestCmap()
    n=data['size']
    face.set_pixel_sizes(0,n)
    order=f.getGlyphOrder()
    assert len(order)==face.num_glyphs and cmap=={ord(c):g for c,g in data['cmap'].items()}
    assert f['name'].getName(1,3,1,1041).toUnicode()==('ワープロゴシック '+ja).rstrip()
    issues=[]
    counts=Counter()
    rendered=set()
    inventory=[]
    bitmap_keys={}
    kanji={s for key,s,l in jis() if l}
    origins={}
    with gzip.open('work/bitmap.jsonl.gz') as inp,gzip.open('work/bitmap.paths.gz') as paths:
        for i,(name,row,line) in enumerate(zip(order,inp,paths,strict=True)):
            meta=json.loads(row)
            g,w,rings=json.loads(line)
            assert name==meta['name']==g
            s=meta['text']
            if s in kanji and not g.endswith('.vert'):
                bitmap_keys.setdefault(meta['bits'],[]).append(s)
            if inventory_source:
                inventory.append([i,g,codes(s),s,meta['source'],meta['glyph'],w,f['hmtx'][g][0],f['vmtx'][g][0]])
            origins[g]=meta['source']
            def error(msg):
                issues.append([path.name,g,codes(s),s,msg])
            aw=f['hmtx'][name][0]
            ah=f['vmtx'][name][0]
            face.load_glyph(i,ft.FT_LOAD_NO_SCALE)
            ol=face.glyph.outline
            points=ol.points
            if ttf:
                if (font.get_glyph_v_origin(i)!=reference.get_glyph_v_origin(i) or
                        font.get_glyph_v_advance(i)!=reference.get_glyph_v_advance(i)):
                    error('vertical metrics differ from OTF')
                rings=[r[:1]+r[:0:-1] for r in rings]
            expected=[]
            ends=[]
            for r in rings:
                expected.extend((x*sx,y*sy) for x,y in r)
                ends.append(len(expected)-1)
            if points!=expected or ol.contours!=ends or any(t&3!=1 for t in ol.tags):
                error('unexpected outline')
            if aw!=w*40*sx or face.glyph.advance.x!=aw or (g not in ['uni3031','uni3032','uni2E3A.vert','uni2E3B.vert'] and ah!=n*40*sy):
                error('metrics')
            if len(s)==1:
                cp=ord(s)
                if (32<=cp<=126 or 0xff61<=cp<=0xff9f) and w!=n//2: error('half width')
                if (0x3041<=cp<=0x3096 or 0x30a0<=cp<=0x30ff or 0x4e00<=cp<=0x9fff or 0xff01<=cp<=0xff60) and w!=n:
                    error('full width')
            if rings:
                if inventory_source:
                    if not MultiLineString([r+[r[0]] for r in rings]).is_simple:
                        error('crossing or contact')
                    if any(collinear(r[k-2],r[k-1],r[k]) for r in rings for k in range(len(r))):
                        error('redundant point')
                counts['contours']+=len(rings)
                counts['points']+=len(points)
                counts['diagonals']+=sum(x!=r[k-1][0] and y!=r[k-1][1] for r in rings for k,(x,y) in enumerate(r))
            face.load_glyph(i,ft.FT_LOAD_RENDER|ft.FT_LOAD_NO_HINTING)
            if face.glyph.bitmap.width and any(face.glyph.bitmap.buffer):
                rendered.add(i)
            elif len(s)!=1 or ord(s) not in BLANK:
                error('blank')
    for s,g in data['cmap'].items():
        if face.get_char_index(ord(s))!=f.getGlyphID(g):
            issues.append([path.name,g,codes(s),s,'cmap'])
    for g,v in data['vert'].items():
        sub=f['GSUB'].table.LookupList.Lookup
        if not any(getattr(t,'mapping',{}).get(g)==v for l in sub for t in l.SubTable):
            issues.append([path.name,g,'','','vert'])
    for s in '「」『』（）【】ー。、…ァっ':
        if shape(font,s,'ttb')!=[f.getGlyphID(data['vert'][data['cmap'][s]])]:
            issues.append([path.name,'',codes(s),s,'vertical shaping'])
    table=[]
    levels=Counter()
    missing=[]
    for key,s,l in jis():
        ids=shape(font,s,'ltr')
        ok=len(ids)==1 and ids[0]!=0 and (ids[0] in rendered or s.isspace())
        if ok and l and f['hmtx'][order[ids[0]]][0]!=n*40*sx:
            ok=False
        if len(s)>1 and ok:
            ok=order[ids[0]]==data['ccmp'].get(s)
        g=order[ids[0]] if ids else ''
        rec=[key,l,codes(s),s,' '.join(src.get(ord(c),'-') for c in s),g,origins.get(g,''),'OK' if ok else 'missing']
        table.append(rec)
        if ok: levels[l]+=1
        else: missing.append(rec)
    assert len(table)==11233
    if inventory_source:
        save('glyphs',['gid','name','unicode','text','source','input_glyph','dots','h_advance','v_advance'],inventory)
        header=['jis','level','unicode','text','input_cmap','output','source','status']
        save('jis',header,table)
        save('missing',header,missing)
        save('same-kanji',['kanji'],[[' '.join(group)] for group in bitmap_keys.values() if len(group)>1])
        save('supplement',header,[r for r in table if '-' in r[4] or len(r[3])>1])
        save('outside',['source','code','text'],[[label,codes(chr(cp)),chr(cp)] for label,m in [('Noto',src),('Mincho',mc)] for cp in sorted(set(m)-set(cmap))])
    result=dict(file=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                glyphs=len(order),unicode=len(cmap),inked=len(rendered),vert=len(data['vert']),
                ccmp=len(data['ccmp']),jis_pass=dict(sorted(levels.items())),jis_missing=len(missing),
                input_missing=len(set(src)-set(cmap)),mincho_missing=len(set(mc)-set(cmap)),
                distinct_jis_kanji_bitmaps=len(bitmap_keys),checks=dict(counts),errors=len(issues))
    print(result,issues[:4],flush=True)
    return result,issues


def verify():
    with ProcessPoolExecutor(3) as pool:
        jobs=[pool.submit(verify_one,style,ext) for ext in ('otf','ttf') for style in STYLES]
        results=[job.result() for job in jobs]
    Path('reports/checks.json').write_text(json.dumps([r for r,i in results],indent=2),'utf8')
    save('issues',['file','glyph','unicode','text','issue'],[x for r,i in results for x in i])
    if any(i or r['jis_missing'] for r,i in results):
        raise RuntimeError('See reports/ for details')

if __name__=='__main__':
    verify()
