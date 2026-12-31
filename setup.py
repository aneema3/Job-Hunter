"""Installs, updates or removes Job Hunter. Started by install.sh (Mac) or install.ps1 (Windows)."""
import json, os, shutil, socket, subprocess, sys, time, urllib.request, webbrowser
SRC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SRC); sys.dont_write_bytecode = True
from base import places, service
KEEP = ('base', 'parts', 'docs', 'run.py', 'setup.py', 'install.sh', 'install.ps1', 'START HERE.html', 'README.md', 'SETUP.md', 'PRIVACY.md', 'LICENSE', 'CONTRIBUTING.md')
REST = ('tests', '.gitignore', '.gitattributes', '.github', '.DS_Store', '__pycache__', 'tools', 'store') # also in a download, but not needed to run
def ping(port):
    try:
        with urllib.request.urlopen(f'http://127.0.0.1:{port}/ping', timeout=2) as r: return json.load(r)
    except Exception: return None
def free(port):
    with socket.socket() as s: return s.connect_ex(('127.0.0.1', port)) != 0
def begin():
    """Starts it and waits until this very copy answers, moving to another address if something else has taken this one."""
    mine = os.path.join(places.RUN, 'server.json'); port = places.settings().get('port', places.PORT)
    for attempt in range(4):
        if not free(port): port = next((p for p in range(places.PORT, places.PORT + 30) if free(p)), None)
        if not port: sys.exit('No free address was found. Restart the computer and try again.')
        places.settings(port=port)
        if os.path.exists(mine): os.remove(mine)
        service.start()
        for _ in range(40):
            now = places.read(mine, {}).get('port') # the server may have had to move
            if now and ping(now): return now
            time.sleep(.25)
        service.stop()
    raise Stopped(f'Job Hunter did not start. Details are in {places.LOGS}')
class Stopped(Exception): pass
def ours(d): return all(os.path.exists(os.path.join(d, *n)) for n in (('setup.py',), ('base', 'VERSION'), ('parts',)))
def inside(p, d): p, d = (os.path.normcase(os.path.realpath(x)) for x in (p, d)); return p == d or p.startswith(d.rstrip(os.sep) + os.sep)
def move_in():
    """Puts this download in the one Job Hunter folder, and leaves no second copy behind."""
    H = places.HOME; new, old = os.path.join(H, '.new'), os.path.join(H, '.old')
    if os.path.exists(os.path.join(H, '.git')): sys.exit(f'{H} holds the source code of Job Hunter, so it is not replaced. Run the command from that folder.')
    if os.path.isdir(H) and not ours(H) and set(os.listdir(H)) - {'data', 'logs', '.new', '.old', '.update', '.DS_Store'}: sys.exit(f'There is already another folder called Job Hunter here:\n{H}\nRename it, then run the command again.')
    places.make()
    for d in (new, old): shutil.rmtree(d, ignore_errors=True)
    os.makedirs(new); os.makedirs(old); names = [n for n in KEEP if os.path.exists(os.path.join(SRC, n))]
    for n in names:
        a, b = os.path.join(SRC, n), os.path.join(new, n)
        if os.path.isdir(a): shutil.copytree(a, b, ignore=shutil.ignore_patterns('__pycache__', '.DS_Store'))
        else: shutil.copyfile(a, b)
    service.stop(); done = []
    try:
        for n in KEEP:
            if os.path.exists(os.path.join(H, n)): places.swap(os.path.join(H, n), os.path.join(old, n))
            done.append(n)
            if n in names: places.swap(os.path.join(new, n), os.path.join(H, n))
    except OSError: put_back(done, names); raise
    return done, names
def put_back(done, names):
    """Puts the version that worked back."""
    H = places.HOME; new, old = os.path.join(H, '.new'), os.path.join(H, '.old'); os.makedirs(new, exist_ok=True)
    for n in done:
        if n in names and os.path.exists(os.path.join(H, n)): places.swap(os.path.join(H, n), os.path.join(new, n))
        if os.path.exists(os.path.join(old, n)): places.swap(os.path.join(old, n), os.path.join(H, n))
def tidy():
    for d in ('.new', '.old'): shutil.rmtree(os.path.join(places.HOME, d), ignore_errors=True)
    if not set(os.listdir(SRC)) - set(KEEP) - set(REST): os.chdir(os.path.expanduser('~')); shutil.rmtree(SRC, ignore_errors=True) # only a plain download: with anything else in it, it stays
    box = os.path.join(places.HOME, '.update') # where the Update button puts a release
    if inside(SRC, box): os.chdir(os.path.expanduser('~')); shutil.rmtree(box, ignore_errors=True)
def install():
    if sys.version_info < (3, 9): sys.exit('Job Hunter needs Python 3.9 or newer.')
    update = os.path.exists(os.path.join(places.DATA, 'settings.json')); here = os.path.realpath(SRC) == os.path.realpath(places.HOME)
    print('Updating Job Hunter. Your data stays as it is.' if update else 'Installing Job Hunter.')
    if here: places.make(); service.stop(); moved = None
    else: moved = move_in()
    print(f'  1 of 3  Everything is in {places.HOME}')
    try: port = begin()
    except (Stopped, RuntimeError) as e:
        if moved and os.path.exists(os.path.join(places.HOME, '.old', 'setup.py')): put_back(*moved); print('The new version did not start. The one you had is back.', file=sys.stderr); begin(); tidy()
        sys.exit(str(e))
    if moved: tidy()
    print('  2 of 3  Job Hunter started')
    url = f'http://localhost:{port}'; print(f'  3 of 3  Ready at {url}\n\nBookmark that page. You can close this window.')
    if not os.environ.get('JOBHUNTER_QUIET'): webbrowser.open(url)
def unsaved(d):
    """What a git project holds that is nowhere else, in plain words. Empty when everything is on its remote."""
    def git(*a):
        r = subprocess.run(['git', '-C', d, *a], capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL); r.check_returncode(); return r.stdout.strip()
    try:
        if os.path.realpath(git('rev-parse', '--show-toplevel')) != os.path.realpath(d): raise OSError
        out = ['changes that are not committed'] if git('status', '--porcelain') else []
        if git('log', '--oneline', '-1', 'HEAD', '--branches', '--tags', '--not', '--remotes'): out.append('commits that are not pushed')
        return out + (['stashed changes'] if git('stash', 'list') else [])
    except (OSError, subprocess.SubprocessError): return ['a git history that could not be checked']
def wipe(p):
    def again(f, q, _): # git keeps read-only files, which Windows refuses to delete
        try: os.chmod(q, 0o700); f(q)
        except OSError: pass
    try: shutil.rmtree(p, onerror=again) if os.path.isdir(p) and not os.path.islink(p) else os.remove(p)
    except OSError: pass
def uninstall():
    H, note = places.HOME, lambda n, t='': os.path.isdir(places.RUN) and open(os.path.join(places.RUN, n), 'w').write(t)
    code = unsaved(H) if os.path.exists(os.path.join(H, '.git')) else []; saved = places.settings().get('saved')
    print(f'This deletes the whole Job Hunter folder, with the code, your profile, jobs and history:\n{H}\n')
    if saved: print(f'Your resumes and cover letters stay in:\n{saved}\n')
    try:
        sure = input('Type UNINSTALL to delete it, or press Return to cancel: ').strip().upper() == 'UNINSTALL'
        if sure and code: # someone who works on Job Hunter: this may exist nowhere else
            print(f'\nThe code has {" and ".join(code)}. Deleting it cannot be undone.'); sure = input('Type DELETE CODE to delete it anyway, or press Return to cancel: ').strip().upper() == 'DELETE CODE'
    except (EOFError, KeyboardInterrupt): sure = False
    if not sure: print('\nCancelled. Nothing was removed.'); note('uninstall.done', '0'); return
    if not ours(H) or inside(os.path.expanduser('~'), H): sys.exit(f'{H} does not look like Job Hunter. Nothing was removed.')
    left = os.path.join(places.RUN, 'left')
    if os.path.exists(left): os.remove(left)
    note('leaving'); print('\nRemoving the extension from your browser...')
    for _ in range(48): # the open page and the extension look every second or so
        if os.path.exists(left): time.sleep(1); break
        time.sleep(.25)
    gone = os.path.exists(left); service.remove(); os.chdir(os.path.expanduser('~'))
    keep = os.path.realpath(saved) if saved and inside(saved, H) else None # can't normally happen: resumes are never lost
    for n in os.listdir(H):
        p = os.path.join(H, n)
        if not (keep and inside(keep, p)): wipe(p)
    try: os.rmdir(H)
    except OSError: pass
    print('\nJob Hunter was removed.' if not os.path.exists(H) else f'\nJob Hunter was removed, except for what is left in:\n{H}')
    print('The extension was removed from your browser. If you added it to another browser, remove it there too.' if gone else 'If the extension is still in your browser, remove “Job Hunter Autofill” at chrome://extensions.')
    if saved: print(f'\nYour resumes and cover letters are in:\n{saved}')
if __name__ == '__main__':
    for s in (sys.stdout, sys.stderr): s and s.reconfigure(errors='replace') # a name this window can't show must not stop it
    uninstall() if 'uninstall' in sys.argv else install()
