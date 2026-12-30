import re
from pathlib import Path
from functools import lru_cache


def jis():
    # EUC-JIS-2004 also accepts JIS X 0212. Only visit rows assigned to plane 2.
    for plane in [1, 2]:
        rows = range(1,95) if plane==1 else [1,3,4,5,8,12,13,14,15,*range(78,95)]
        for row in rows:
            for cell in range(1,95):
                code = (b'' if plane==1 else b'\x8f') + bytes([160+row,160+cell])
                try:
                    s = code.decode('euc_jis_2004')
                except UnicodeDecodeError:
                    continue
                if plane==2:
                    level=4
                elif row<14:
                    level=0
                elif (16,1)<=(row,cell)<=(47,51):
                    level=1
                elif (48,1)<=(row,cell)<=(84,6):
                    level=2
                else:
                    level=3
                yield f'{plane}-{row:02}-{cell:02}',s,level


@lru_cache
def jiskan():
    raw = Path('vendor/jiskan24-2003-1.bdf').read_text(encoding='ascii')
    return {name:bytes.fromhex(bits) for name,bits in
            re.findall(r'STARTCHAR (\d-\d\d-\d\d)\n[^B]+BBX [^\n]+\nBITMAP\n([0-9A-Fa-f\n]+)ENDCHAR',raw)}


def codes(s):
    return ' '.join(f'U+{ord(c):04X}' for c in s)
