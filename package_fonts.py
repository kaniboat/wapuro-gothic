"""Package only verified release assets and reproducible build inputs."""
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

VERSION = '1.200'
BASE = f'WapuroGothic-{VERSION}'
FORMATS = ('otf', 'ttf')
FONTS = [f'WapuroGothic-{s}.{ext}' for ext in FORMATS
         for s in ('Regular', 'TateBaikaku', 'YokoBaikaku')]
NOTICES = {'OFL.txt': 'LICENSE', 'NOTICE.txt': 'NOTICE.txt', 'MIT-irori.txt': 'vendor/LICENSE'}


def sync_notices():
    """Refresh the documents even when packaging existing fonts without a new build."""
    original = Path('inputs/OFL.txt').read_bytes()
    expected = json.loads(Path('inputs.lock.json').read_text('utf8'))['OFL.txt']
    if sha256(original).hexdigest() != expected or not Path('LICENSE').read_bytes().endswith(original):
        raise ValueError('LICENSE must retain the original Noto OFL 1.1 text')
    for dest in [Path('prototypes'), Path('release')]:
        dest.mkdir(exist_ok=True)
        for name, source in NOTICES.items():
            copyfile(source, dest / name)
    copyfile('docs/usage.txt', 'release/使用方法.txt')


def development_files():
    for name in ['build.py', 'package_fonts.py', 'inputs.lock.json', 'README.md',
                 'LICENSE', 'LICENSE-CODE', 'NOTICE.txt', 'settings.json', 'requirements.txt',
                 'requirements-specimen.txt', 'vendor/LICENSE', 'vendor/jiskan24-2003-1.bdf']:
        yield Path(name)
    for name in json.loads(Path('inputs.lock.json').read_text('utf8')):
        yield Path('inputs') / name
    for name in NOTICES:
        yield Path('prototypes') / name
    for pattern in ['src/*.py', 'vendor/*.py', 'docs/*.md', 'docs/usage.txt',
                    'work/bitmap.*', 'work/trial*.*', 'reports/*.tsv', 'reports/*.csv',
                    'reports/checks.json', 'reports/windows.json', 'reports/rebuild.txt',
                    'proofs/*.png', 'prototypes/WapuroGothic-Trial*.otf', f'output/pdf/{BASE}.pdf']:
        yield from Path('.').glob(pattern)
    for ext in FORMATS:
        yield Path('dist') / f'{BASE}-{ext.upper()}.zip'


def package(report, ext=None):
    dev = ext is None
    base = BASE + ('-Development' if dev else '-' + ext.upper())
    output = Path('.' if dev else 'dist') / (base + '.zip')
    output.parent.mkdir(exist_ok=True)
    selected = [row for row in report if dev or row['file'].endswith('.' + ext)]
    files = [Path('release') / row['file'] for row in selected]
    files.extend(Path('release') / name for name in [*NOTICES, '使用方法.txt'])
    if dev:
        files.extend(development_files())
    temp = output.with_suffix('.zip.tmp')
    with ZipFile(temp, 'w') as archive:
        for p in sorted(files):
            entry = ZipInfo(base + '/' + (p.as_posix() if dev else p.name))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, p.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=6)
    with ZipFile(temp) as archive:
        if archive.testzip() is not None:
            raise ValueError('Invalid package')
        for row in selected:
            f = base + ('/release/' if dev else '/') + row['file']
            if sha256(archive.read(f)).hexdigest() != row['sha256']:
                raise ValueError(f'Packaged font mismatch: {f}')
    temp.replace(output)
    print(output, len(files), sha256(output.read_bytes()).hexdigest())


if __name__ == '__main__':
    sync_notices()
    report = json.loads(Path('reports/checks.json').read_text('utf8'))
    if sorted(row['file'] for row in report) != sorted(FONTS):
        raise ValueError('Expected three OTFs and three TTFs in reports/checks.json')
    for row in report:
        path = Path('release') / row['file']
        if row['errors'] or row['jis_missing'] or sha256(path.read_bytes()).hexdigest() != row['sha256']:
            raise ValueError(f'Unverified font: {path}')
    for ext in FORMATS:
        package(report, ext)
    package(report)
