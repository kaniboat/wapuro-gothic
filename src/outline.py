from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from collections import Counter
from smoother import Smoother, SCALE
from path import collinear
from prepare import decode


def clean(path):
    points=[]
    for p in path:
        if points and points[-1]==p:
            continue
        while len(points)>=2 and collinear(points[-2],points[-1],p):
            points.pop()
        points.append(p)
    while len(points)>2:
        if collinear(points[-2],points[-1],points[0]):
            points.pop()
        elif collinear(points[-1],points[0],points[1]):
            points.pop(0)
        else:
            break
    return points


def trace(args):
    line,n=args
    row=json.loads(line)
    a=decode(row)
    s=Smoother(a[::-1].tolist())
    s.smooth()
    width=row['advance']
    ox=width+row['x']*SCALE
    oy=(round(n*.88)-row['y']-row['h'])*SCALE+n//2
    paths=s.vectorize(ox,oy)
    # Shared point contacts are rare. Split a self-touch into individual rings.
    rings=[]
    while paths:
        p=clean(paths.pop())
        if len(p)<3:
            raise ValueError(row['name'])
        if len(set(p))<len(p):
            seen={}
            for i,pt in enumerate(p):
                if pt in seen:
                    j=seen[pt]
                    paths.extend([p[j:i],p[:j]+p[i:]])
                    break
                seen[pt]=i
        else:
            rings.append(p)
    # Paired right angles can touch at one grid corner. Bevel each by 1 unit.
    counts=Counter(pt for ring in rings for pt in ring)
    if len(counts)<sum(map(len,rings)):
        def bevel(ring):
            for i,(x,y) in enumerate(ring):
                if counts[x,y]==1:
                    yield x,y
                    continue
                for a,b in [ring[i-1],ring[(i+1)%len(ring)]]:
                    assert (x==a) != (y==b)
                    yield x+(a>x)-(a<x),y+(b>y)-(b<y)
        rings=[list(bevel(p)) for p in rings]
    if row['text'] in ('—','―') and len(rings)==1 and len(rings[0])==4:
        xs,ys=zip(*rings[0])
        if row['name'].endswith('.vert'):
            top=round(n*.88)*38+n//2
            rings=[[(x,top if y==max(ys) else top-n*40) for x,y in rings[0]]]
        else:
            rings=[[(0 if x==min(xs) else n*40,y) for x,y in rings[0]]]
    if 0x2500<=ord(row['text'][0])<=0x257f:
        base=round(n*.88)*38+n//2
        def edge(x,y):
            if x==ox: x=0
            if x==ox+n*38: x=n*40
            if y==base-n*38: y=base-n*40
            return x,y
        rings=[[edge(*pt) for pt in p] for p in rings]
    if not rings and a.any():
        raise ValueError(row['name'])
    return [row['name'],width,rings]


def vectorize(prefix,n,workers):
    with gzip.open(prefix+'.jsonl.gz') as inp, gzip.GzipFile(prefix+'.paths.gz','wb',mtime=0,compresslevel=2) as out:
        jobs=((line,n) for line in inp)
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for i,r in enumerate(pool.map(trace,jobs,chunksize=96,buffersize=workers*3)):
                out.write((json.dumps(r,separators=(',',':'))+'\n').encode())
                if i%10000==0: print('vectorized',i,flush=True)
