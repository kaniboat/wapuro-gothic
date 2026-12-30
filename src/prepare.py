import base64
import gzip
import json
import hashlib
import unicodedata
from pathlib import Path
from fontTools.ttLib import TTFont
import numpy as np
import freetype
from raster import Raster
from charset import jis,jiskan

def substitutions(font):
    single, lig = {}, {}
    if 'GSUB' not in font:
        return single,lig
    table = font['GSUB'].table
    scripts = {x.ScriptTag:x.Script for x in table.ScriptList.ScriptRecord}
    script = scripts.get('kana') or scripts.get('DFLT') or scripts.get('latn')
    if not script:
        return single,lig
    lang = next((x.LangSys for x in script.LangSysRecord if x.LangSysTag=='JAN '),script.DefaultLangSys)
    for i in lang.FeatureIndex:
        f = table.FeatureList.FeatureRecord[i]
        if f.FeatureTag not in ['vert','hwid','ccmp','locl']:
            continue
        m = single.setdefault(f.FeatureTag,{})
        for j in f.Feature.LookupListIndex:
            for sub in table.LookupList.Lookup[j].SubTable:
                sub=getattr(sub,'ExtSubTable',sub)
                mapping=getattr(sub,'mapping',{})
                if mapping:
                    m.update({a:mapping.get(b,b) for a,b in m.items()})
                    m.update(mapping)
                if f.FeatureTag=='ccmp':
                    for a,ls in getattr(sub,'ligatures',{}).items():
                        for l in ls:
                            lig[a,*l.Component]=l.LigGlyph
    return single,lig


def encode(a):
    return base64.b64encode(np.packbits(a,axis=1).tobytes()).decode()


def decode(row):
    bits=np.frombuffer(base64.b64decode(row['bits']),np.uint8).reshape(row['h'],-1)
    return np.unpackbits(bits,axis=1)[:,:row['w']]


def prepare(cfg, prefix, subset=None):
    file=Path(cfg['input'].format(weight=cfg['weight']))
    font=TTFont(file)
    cmap=font.getBestCmap()
    maps,lig=substitutions(font)
    n=cfg['size']
    assert n%2==0
    r=Raster(file,n,cfg['hint'],cfg['mode'],cfg['threshold'])
    units=font['head'].unitsPerEm
    data=dict(cfg,sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
              version=font['name'].getDebugName(5),copyright=font['name'].getDebugName(0),
              freetype=freetype.version(),cmap={},vert={},ccmp={},issues=[])
    rows=[]
    def add(name,s,g,source='input',index=None):
        mark=unicodedata.category(s[0])=='Mn' or s[0] in '⃞⃝'
        half=ord(s[0]) in range(32,127) or s in ['¥','\xa0','\u2002','₩'] or 0xff61<=ord(s[0])<=0xffdc or 0xffe8<=ord(s[0])<=0xffee
        width=n//2 if half else n
        if s in ['⸺','⸻']:
            width=n*(2 if s=='⸺' else 3)
        dx=0
        dy=0
        if g is not None:
            adv=font['hmtx'][g][0]
            if not adv: mark=True
            gid=font.getGlyphID(g)
            a,x,top=r.pixels(gid)
            if half and adv>units*.56:
                # Alternative sources without hwid use one common horizontal scale.
                from PIL import Image
                if a.size:
                    a=np.asarray(Image.fromarray(a).resize((max(1,round(a.shape[1]/2)),a.shape[0]),0))
                x=round(x/2)
                adv/=2
            if not mark:
                x+=round((width-adv*n/units)/2)
            elif x>=0:
                x-=n//2
            y=round(n*.88)-top
            # Keep true overhangs, including Latin accents and zero-advance marks.
            dx=min(x,0)
            dy=min(y,0)
            h,w=a.shape
            buf=np.zeros((max(n,y+h)-dy,max(width,x+w)-dx),np.uint8)
            buf[y-dy:y-dy+h,x-dx:x-dx+w]=a
            if not buf.any() and not s.isspace() and ord(s[0]) not in [0x115f,0x1160,0x3164,0xffa0]:
                data['issues'].append([name,s,'empty'])
        else:
            from PIL import Image
            bits=jiskan()[index]
            buf=np.unpackbits(np.frombuffer(bits,np.uint8)).reshape(24,24)
            if n!=24:
                buf=np.asarray(Image.fromarray(buf).resize((n,n),0))
            if mark: dx=-width
            source='Jiskan24 '+index
        rows.append(dict(name=name,text=s,source=source,glyph=g,advance=0 if mark else width,
                         x=dx,y=dy,h=buf.shape[0],w=buf.shape[1],bits=encode(buf)))
    add('.notdef','�',font.getGlyphOrder()[0])
    jis_map={s:key for key,s,_ in jis()}
    chars=set(map(chr,cmap))
    if cfg['supplement']:
        chars.update(s for s in jis_map if len(s)==1)
        chars.add('‾')
    if subset is not None:
        chars.intersection_update(subset)
    for s in sorted(chars):
        cp=ord(s)
        g=cmap.get(cp)
        if cfg['supplement'] and s in '⦅⦆‾':
            g=cmap.get(ord(dict(zip('⦅⦆‾','｟｠￣'))[s]))
        if not g and s not in jis_map:
            continue
        if cp<127 or s in ['¥','₩','\xa0']:
            g=maps.get('hwid',{}).get(g,g)
        else:
            g=maps.get('locl',{}).get(g,g)
        name=f'uni{cp:04X}' if cp<=65535 else f'u{cp:X}'
        add(name,s,g,index=jis_map.get(s))
        data['cmap'][s]=name
        vg=maps.get('vert',{}).get(g)
        if vg and vg!=g:
            add(name+'.vert',s,vg)
            data['vert'][name]=name+'.vert'
    for s,key in jis_map.items():
        if len(s)==1 or not all(c in chars for c in s):
            continue
        g=lig.get(tuple(cmap.get(ord(c)) for c in s))
        if g or cfg['supplement']:
            name='jis'+key.replace('-','')
            add(name,s,g,index=key)
            data['ccmp'][s]=name
            vg=maps.get('vert',{}).get(g)
            if vg:
                add(name+'.vert',s,vg)
                data['vert'][name]=name+'.vert'
    with gzip.GzipFile(prefix+'.jsonl.gz','wb',mtime=0) as out:
        for row in rows:
            out.write((json.dumps(row,ensure_ascii=False)+'\n').encode())
    Path(prefix+'.json').write_text(json.dumps(data,ensure_ascii=False,indent=1),encoding='utf8')
    print(prefix,len(rows),data['issues'][:30],flush=True)
    return data
