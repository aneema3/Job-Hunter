"""Makes the two files of a release in dist/: the download, and the extension for the Chrome Web Store. Only files that git knows are taken, so nothing personal gets in. Run: python3 tools/package.py"""
import hashlib, json, os, re, subprocess, sys, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); sys.dont_write_bytecode = True
from setup import KEEP
EXT = 'parts/autofill/extension/'
def text(p):
    with open(os.path.join(ROOT, p), encoding='utf-8') as f: return f.read()
def pack(name, files):
    p = os.path.join(ROOT, 'dist', name); os.makedirs(os.path.dirname(p), exist_ok=True)
    with zipfile.ZipFile(p, 'w', zipfile.ZIP_DEFLATED) as z:
        for n, b in sorted(files.items()): i = zipfile.ZipInfo(n, (2026, 1, 1, 0, 0, 0)); i.external_attr = 0o644 << 16; i.compress_type = zipfile.ZIP_DEFLATED; z.writestr(i, b)
    with open(p, 'rb') as f: b = f.read()
    print(f'{p}  {len(b) // 1024} KB  sha256 {hashlib.sha256(b).hexdigest()}'); return p
def main():
    git = lambda *a: subprocess.run(['git', '-C', ROOT, *a], check=True, capture_output=True, text=True).stdout
    if git('status', '--porcelain') and '--anyway' not in sys.argv: sys.exit('Commit your changes first.')
    v = text('base/VERSION').strip(); m = json.loads(text(EXT + 'manifest.json')); page = re.search(r'<meta name="version" content="([^"]+)"', text('START HERE.html')).group(1)
    if len({v, m['version'], page}) != 1: sys.exit(f'The versions differ: {v}, {m["version"]}, {page}')
    L = [n for n in git('ls-files', '-z').split('\0') if n]; read = lambda n: open(os.path.join(ROOT, n), 'rb').read()
    pack('Job-Hunter.zip', {'Job-Hunter/' + n: read(n) for n in L if n.split('/')[0] in KEEP and not n.startswith('docs/pictures/')})
    m.pop('key') # the store gives the extension its own id
    pack('Job-Hunter-Autofill.zip', {**{n[len(EXT):]: read(n) for n in L if n.startswith(EXT)}, 'manifest.json': json.dumps(m, indent=1, ensure_ascii=False).encode()})
if __name__ == '__main__': main()
