"""Windows-only private, in-memory GDI test. No system-wide installation."""
import ctypes as ct
from ctypes import wintypes as wt
import json
from pathlib import Path
from compile_otf import STYLES

gdi=ct.WinDLL('gdi32',use_last_error=True)
H=wt.HANDLE
def api(name,result,*args):
    fn=getattr(gdi,name)
    fn.restype=result
    fn.argtypes=args
    return fn

add=api('AddFontMemResourceEx',H,ct.c_void_p,wt.DWORD,H,ct.POINTER(wt.DWORD))
remove=api('RemoveFontMemResourceEx',wt.BOOL,H)
create=api('CreateFontW',H,*([ct.c_int]*5+[wt.DWORD]*8+[wt.LPCWSTR]))
dc=api('CreateCompatibleDC',H,H)
select=api('SelectObject',H,H,H)
delete=api('DeleteObject',wt.BOOL,H)
close=api('DeleteDC',wt.BOOL,H)
getname=api('GetTextFaceW',ct.c_int,H,ct.c_int,wt.LPWSTR)
getsize=api('GetTextExtentPoint32W',wt.BOOL,H,wt.LPCWSTR,ct.c_int,ct.POINTER(wt.SIZE))
getids=api('GetGlyphIndicesW',wt.DWORD,H,wt.LPCWSTR,ct.c_int,ct.POINTER(wt.WORD),wt.DWORD)
draw=api('TextOutW',wt.BOOL,H,ct.c_int,ct.c_int,wt.LPCWSTR,ct.c_int)


def check(en,ja,sx,sy,ext):
    path=Path('release/WapuroGothic-'+(en or 'Regular')+'.'+ext)
    data=path.read_bytes()
    family=('ワープロゴシック '+ja).rstrip()
    count=wt.DWORD()
    resource=add(data,len(data),None,ct.byref(count))
    if not resource:
        raise ct.WinError(ct.get_last_error())
    device=dc(None)
    handle=create(-48,0,0,0,400,0,0,0,128,0,0,4,0,family)
    old=select(device,handle)
    try:
        face=ct.create_unicode_buffer(128)
        getname(device,128,face)
        s='あ永議鬱「」ー。ＡA0ｱ'
        ids=(wt.WORD*len(s))()
        assert getids(device,s,len(s),ids,1)==len(s)
        size=wt.SIZE()
        assert getsize(device,s,len(s),ct.byref(size))
        assert draw(device,0,0,s,len(s))
        result=dict(file=path.name,font=face.value,text=s,width=size.cx,height=size.cy,gids=list(ids))
        print(result)
        assert face.value in [family,('Wapuro Gothic '+en).rstrip()]
        assert 65535 not in ids and size.cx==504*sx
        return result
    finally:
        select(device,old)
        delete(handle)
        close(device)
        remove(resource)


if __name__=='__main__':
    results=[check(*s,ext) for ext in ('otf','ttf') for s in STYLES]
    Path('reports/windows.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),'utf8')
