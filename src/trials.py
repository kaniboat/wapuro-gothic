from raster import Raster
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import csv

weights = ['Regular','Medium','Bold']
sample = 'あぬぱッゴー永田器書議鬱鷹龍。'
dense = '警響機識曜橋競親議鬱鷹龍驚鑑藤魔職難隣離警複雑濃護優築録饗織黒麗霧薔薇轟髙邊國驛醫麺鬚齋鱗躍鬣劃'
def trials():
    im = Image.new('RGB',(1350, 56+15*79),'#faf9f4')
    dr = ImageDraw.Draw(im)
    font = ImageFont.truetype('inputs/Medium.otf',19)
    dr.text((18,10),'24 px    /    FreeType    •    H = hinted    U = unhinted    /    enlarged ×3',font=font,fill='#076460')
    with open('reports/trials.csv','w',newline='') as out:
        writer=csv.writer(out)
        writer.writerow(('weight','mode','hint','threshold','ink_dense','black_3x3_dense','horizontal_runs_dense','vertical_runs_dense','ink_sample'))
        y=55
        for w in weights:
            for mode,h,t in [('mono',True,128),('mono',False,128),('gray',True,128),('gray',False,128),('gray',False,150)]:
                r=Raster(f'inputs/{w}.otf',24,h,mode,t)
                def get(txt):
                    return np.stack([r.cell(r.face.get_char_index(ord(c)),24) for c in txt])
                a=get(dense)
                b=get(sample)
                black=np.lib.stride_tricks.sliding_window_view(a,(3,3),axis=(1,2)).all(axis=(-1,-2)).sum()/len(a)
                runs=[(np.diff(np.pad(a,((0,0),(1,1),(1,1))),axis=k)==1).sum()/len(a)/24 for k in [2,1]]
                writer.writerow([w,mode,h,t if mode=='gray' else '',*[round(x,4) for x in [a.mean(),black,*runs,b.mean()]]])
                label=w+'  '+('H' if h else 'U')+'  '+(mode if mode=='mono' else str(t))
                dr.text((18,y+15),label,font=font,fill='#076460')
                strip = Image.fromarray(255-255*np.hstack(b))
                im.paste(strip.resize((len(sample)*72,72),0),(210,y))
                y+=79
    im.save('proofs/raster.png')

if __name__=='__main__':
    trials()
