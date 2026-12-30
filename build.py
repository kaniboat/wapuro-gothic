"""Build from the project root using CPython 3.14."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import shutil
import urllib.request
import zipfile

ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
sys.path[:0]=[str(ROOT/p) for p in ('src','vendor')]

def inputs():
    noto='https://raw.githubusercontent.com/notofonts/noto-cjk/Sans2.004/'
    urls={w+'.otf':noto+'Sans/OTF/Japanese/NotoSansCJKjp-'+w+'.otf' for w in ['Regular','Medium','Bold']}
    urls['OFL.txt']=noto+'LICENSE'
    urls['mincho.zip']='https://github.com/irori/wapuro-mincho/releases/download/v2.1/wapuro-mincho-2.1.zip'
    for name,sha in json.loads(Path('inputs.lock.json').read_text('utf8')).items():
        file=Path('inputs')/name
        if not file.exists():
            if name=='wapuro-mincho.ttf':
                with zipfile.ZipFile('inputs/mincho.zip') as z:
                    data=z.read(name)
            else:
                with urllib.request.urlopen(urls[name],timeout=120) as r:
                    data=r.read()
            if hashlib.sha256(data).hexdigest()!=sha:
                raise ValueError('Checksum mismatch '+name)
            file.write_bytes(data)
        if hashlib.sha256(file.read_bytes()).hexdigest()!=sha:
            raise ValueError('Checksum mismatch '+name)
    for dest in ['prototypes','release']:
        shutil.copyfile('inputs/OFL.txt',dest+'/OFL.txt')
        shutil.copyfile('vendor/LICENSE',dest+'/MIT-irori.txt')
        shutil.copyfile('NOTICE.txt',dest+'/NOTICE.txt')
    shutil.copyfile('docs/usage.txt','release/使用方法.txt')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('stage',nargs='?',default='all',
                        choices=['all','fetch','raster','trace','font','proof','verify','windows'])
    parser.add_argument('--config',default='settings.json')
    args=parser.parse_args()
    cfg=json.loads(Path(args.config).read_text('utf8'))
    for d in ['work','reports','proofs','inputs','release','prototypes']:
        Path(d).mkdir(exist_ok=True)
    def do(stage):return args.stage in ('all',stage)
    prefix='work/bitmap'
    if do('fetch'):
        inputs()
    if do('raster'):
        from prepare import prepare
        prepare(cfg,prefix)
    if do('trace'):
        from outline import vectorize
        vectorize(prefix,cfg['size'],cfg['workers'])
    if do('font'):
        from compile_otf import compile_all
        compile_all(prefix)
    if do('proof'):
        from proofs import prototypes,compare,specimen
        prototypes(cfg)
        compare(cfg)
        specimen()
    if do('verify'):
        from verify import verify
        verify()
    if do('windows') and sys.platform=='win32':
        import runpy
        runpy.run_module('windows_test',run_name='__main__')

if __name__=='__main__':
    main()
