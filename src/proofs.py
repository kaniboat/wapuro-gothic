import json
import gzip
from functools import lru_cache
from pathlib import Path
import freetype as ft
import uharfbuzz as hb
from PIL import Image,ImageDraw,ImageFont
from compile_otf import compile_one,STYLES
from prepare import prepare,decode
from outline import vectorize
from trials import weights,dense,sample,trials

ink='#142c31'
red='#ac3a23'
paper='#fffef8'
teal='#00665f'
normal='release/WapuroGothic-Regular.otf'
tall='release/WapuroGothic-TateBaikaku.otf'
wide='release/WapuroGothic-YokoBaikaku.otf'
source='inputs/Regular.otf'
mincho='inputs/wapuro-mincho.ttf'
test='あぱッゴー永書議鬱鷹。'
extra='ワープロゴシック印刷見本東京駅前郵便局日本語文章横書縦倍角見出複雑漢字半濁点（）「」、。！？'

@lru_cache(None)
def load(path):
    return ft.Face(path),hb.Font(hb.Face(Path(path).read_bytes()))


def run(im,path,text,x,y,px,color=ink,vertical=False):
    face,font=load(path)
    face.set_pixel_sizes(0,px)
    b=hb.Buffer()
    b.add_str(text)
    b.guess_segment_properties()
    b.language='ja'
    b.direction='ttb' if vertical else 'ltr'
    hb.shape(font,b)
    scale=px/face.units_per_EM
    for gi,p in zip(b.glyph_infos,b.glyph_positions):
        assert gi.codepoint, (text,path)
        face.load_glyph(gi.codepoint,ft.FT_LOAD_RENDER|ft.FT_LOAD_NO_HINTING)
        slot=face.glyph
        m=slot.bitmap
        if m.width and m.rows:
            mask=Image.frombytes('L',(m.width,m.rows),bytes(m.buffer))
            im.paste(color,(round(x+p.x_offset*scale)+slot.bitmap_left,
                            round(y-p.y_offset*scale)-slot.bitmap_top),mask)
        x+=p.x_advance*scale
        y-=p.y_advance*scale
    return x,y


def sheet(title,label,width,height):
    im=Image.new('RGB',(width,height),paper)
    d=ImageDraw.Draw(im)
    d.rectangle((48,41,65,83),fill=red)
    run(im,normal,title,87,82,45)
    d.text((width-49,68),label,font=ImageFont.truetype('inputs/Medium.otf',23),anchor='rm',fill=teal)
    d.line((48,112,width-48,112),fill=ink,width=3)
    return im,d


def compare(cfg):
    global source
    source=cfg['input'].format(weight=cfg['weight'])
    im,d=sheet('斜め補間の比較','01   /   FORM STUDY      +      24 DOT',1730,810)
    rows={r['text']:decode(r) for r in map(json.loads,gzip.open('work/bitmap.jsonl.gz')) if not r['name'].endswith('.vert')}
    for i,(label,path) in enumerate([('Noto Sans CJK JP',source),('二値ビットマップ',None),('ワープロゴシック',normal),('ワープロ明朝',mincho)]):
        y=148+i*157
        d.text((48,y+51),label,font=ImageFont.truetype('inputs/Medium.otf',18),fill=red if i==2 else teal)
        for j,c in enumerate(test):
            x=240+j*132
            if path:
                run(im,path,c,x,y+102,120)
            else:
                a=rows[c]
                mask=Image.fromarray(a*255).resize((114,114),0)
                im.paste(ink,(x+3,y+2),mask)
        d.line((48,y+135,1682,y+135),fill='#c1d0ca')
    im.save('proofs/compare.png')
    im,d=sheet('拡大印字　あ・永・議','02   /   CONTOUR DETAIL',1520,1320)
    for i,(label,path) in enumerate([('２４ドット',None),('ワープロゴシック',normal),('ワープロ明朝',mincho)]):
        y=165+380*i
        run(im,normal,label,47,y+171,23,red if i==1 else teal)
        for j,c in enumerate('あ永議'):
            x=310+j*398
            if path:
                run(im,path,c,x,y+302,350)
            else:
                mask=Image.fromarray(rows[c]*255).resize((336,336),0)
                im.paste(ink,(x+7,y+8),mask)
    im.save('proofs/detail.png')
    im,d=sheet('ウェイト試作','03   /   MONOCHROME      +      HINTING ON',1650,700)
    for i,w in enumerate(weights):
        y=155+i*176
        d.text((48,y+40),w,font=ImageFont.truetype('inputs/Medium.otf',30),fill=red if w==cfg['weight'] else teal)
        run(im,'prototypes/WapuroGothic-Trial'+w+'.otf',test,209,y+101,124)
        d.line((48,y+143,1602,y+143),fill='#c1d0ca')
    im.save('proofs/weights.png')


def specimen():
    im,d=sheet('ワープロゴシック','04   /   PRINT SAMPLE      +      24 DOT',1580,1180)
    run(im,normal,'文書番号  ６３－０４',53,173,30,teal)
    run(im,normal,'昭和六十三年四月一日',740,173,30,teal)
    run(im,wide,'春の星空観察会',47,300,71)
    run(im,normal,'市立科学館　天文普及係',54,379,43,red)
    lines=['屋上の望遠鏡で、春の夜空をのぞいてみませんか。','北斗七星を目印に、赤く輝く星を探しましょう。','当日は、星座早見盤をお配りします。']
    for i,s in enumerate(lines):run(im,normal,s,53,467+i*62,41)
    d.line((52,645,1043,645),fill=ink,width=2)
    run(im,tall,'日時',51,763,49,teal)
    run(im,normal,'四月十六日（土）　午後七時より',207,746,46)
    run(im,tall,'会場',51,896,49,teal)
    run(im,normal,'市立科学館　屋上観測室',207,877,46)
    d.line((52,951,1043,951),fill=ink,width=2)
    for i,s in enumerate(['ABC 0123 / ＡＢＣ ０１２３　ﾊﾝｶｸ ｶﾞｯﾂﾎﾟｰｽﾞ','αβγ Ω　АБВ Я　あいうえお　ぁぃぅぇぉ　ぱぴぷぺぽ','印刷　機械　図書館　鬱　鷹　齋　髙　𠮟　𠮷　か゚　ㇷ゚']):
        run(im,normal,s,52,1006+i*56,35)
    d.rectangle((1094,153,1530,1125),outline=teal,width=2)
    run(im,normal,'「春の大曲線」',1444,213,64,red,True)
    for i,s in enumerate(['ひしゃくの柄を、そっと延ばす。','オレンジ色のアークトゥルス、','その先に青白いスピカが光る。']):
        run(im,normal,s,1336-i*81,218,49,ink,True)
    im.save('proofs/specimen.png')
    im,d=sheet('縦組みと倍角','05   /   VERTICAL FORMS',1430,1200)
    for i,(label,path,x) in enumerate([('通常',normal,1190),('縦倍角',tall,755),('横倍角',wide,305)]):
        run(im,normal,label,x-len(label)*18,191,36,teal)
        run(im,path,'「ワープロ。」',x,238,64,ink,True)
        if i!=1:
            run(im,path,'（ぱっ）…',x,733,64,red,True)
        if i<2:d.line((x-207,150,x-207,1140),fill='#c1d0ca')
    im.save('proofs/vertical.png')


def prototypes(cfg):
    trials()
    for w in weights:
        prefix='work/trial'+w
        prepare(dict(cfg,weight=w,input='inputs/{weight}.otf',mode='mono',hint=True,size=24),
                prefix,set(test+sample+dense+extra+''.join(map(chr,range(32,127)))+''.join(map(chr,range(0x3041,0x3100)))))
        vectorize(prefix,24,2)
        compile_one(prefix,STYLES[0],True)


if __name__=='__main__':
    cfg=json.loads(Path('settings.json').read_text('utf8'))
    prototypes(cfg)
    compare(cfg)
    specimen()
