"""Saves a copy of every finished file in a folder the student chose, outside Job Hunter, so uninstalling never touches it.
A file the student changed, or one that was there before, is never overwritten or deleted."""
import hashlib, os, re, subprocess, sys
from base import places
NAME = 'Job Hunter Resumes'
def suggested(): return os.path.join(os.path.expanduser('~'), NAME)
def safe(t, most): return re.sub(r'\s+', ' ', re.sub(r'[\\/:*?"<>|\x00-\x1f\x7f]', ' ', str(t or ''))).strip('. ')[:most].strip('. ')
def name(company, title): return ' - '.join(x for x in (safe(company, 40), safe(title, 60)) if x) or 'Job'
def digest(p):
    try:
        with open(p, 'rb') as f: return hashlib.sha256(f.read()).hexdigest()
    except FileNotFoundError: return None
def free(folder, n):
    """This name, or with a number when it is taken."""
    a, b = os.path.splitext(n) if re.search(r'\.(pdf|docx)$', n) else (n, ''); k = 1
    while os.path.lexists(os.path.join(folder, n)): k += 1; n = f'{a} {k}{b}'
    return n
def ask():
    """The computer's own window for choosing a folder. -> path, or None when it was cancelled"""
    if sys.platform == 'darwin': c = ['/usr/bin/osascript', '-e', 'tell me to activate', '-e', 'POSIX path of (choose folder with prompt "Where should Job Hunter save your resumes?" default location (path to home folder))']
    elif os.name == 'nt': c = ['powershell', '-NoProfile', '-STA', '-Command', "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Add-Type -AssemblyName System.Windows.Forms; $o=New-Object Windows.Forms.Form -Property @{TopMost=$true}; $d=New-Object Windows.Forms.FolderBrowserDialog; $d.Description='Where should Job Hunter save your resumes?'; if($d.ShowDialog($o) -eq 'OK'){$d.SelectedPath}"]
    else: raise ValueError('Type the folder instead.')
    try: r = subprocess.run(c, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=600, stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    except (OSError, subprocess.TimeoutExpired): raise ValueError('The window for choosing a folder could not be opened. Type the folder instead.')
    if r.returncode and '-128' not in r.stderr: raise ValueError('The window for choosing a folder could not be opened. Type the folder instead.')
    return r.stdout.strip() or None

class Saver:
    def __init__(self, folder):
        self.file = os.path.join(folder, 'folder.json'); self.problem = None
        try: x = places.read(self.file, {})
        except ValueError: x = {}
        x = x if isinstance(x, dict) else {}; self.path = x['path'] if isinstance(x.get('path'), str) else None; self.jobs = x['jobs'] if isinstance(x.get('jobs'), dict) else {}
    def keep(self): places.write(self.file, dict(path=self.path, jobs=self.jobs))
    def choose(self, p):
        if not isinstance(p, str) or not p.strip(): raise ValueError('Choose a folder.')
        p = os.path.normpath(os.path.expanduser(p.strip())); real, home = os.path.normcase(os.path.realpath(p)), os.path.normcase(os.path.realpath(places.HOME))
        if not os.path.isabs(p): raise ValueError('Give the whole path of the folder.')
        if real == home or real.startswith(home + os.sep): raise ValueError('This folder belongs to Job Hunter and is removed when you uninstall it. Choose another one.')
        try: # now, so the computer asks for access while the person is here
            os.makedirs(p, exist_ok=True); t = os.path.join(p, '.job-hunter-test')
            with open(t, 'w') as f: f.write('')
            os.remove(t)
        except OSError: raise ValueError('Job Hunter can’t save in this folder. Allow access if your computer asked, or choose another one.')
        if p != self.path: self.path, self.jobs = p, {}
        self.problem = None; self.keep(); places.settings(saved=p)
    def put(self, i, company, title, what, info):
        """Saves the files that are new since the last time."""
        if not self.path: return
        if not os.path.isdir(self.path): self.problem = 'Job Hunter can’t find the folder for your resumes. Put it back, or choose another one.'; return
        j = self.jobs.setdefault(i, dict(folder=None, files={})); new = [(k, p) for k, p in info['path'].items() if not info['problems'].get(k) and os.path.isfile(p) and (j['files'].get(f'{what}.{k}') or {}).get('key') != info['key']]
        if not new: return
        if not j['folder']: j['folder'] = free(self.path, name(company, title))
        d = os.path.join(self.path, j['folder']); os.makedirs(d, exist_ok=True)
        for k, p in new:
            old = j['files'].get(f'{what}.{k}') or {}; was = os.path.join(d, old['name']) if old else ''; ours = bool(old) and digest(was) == old['sha']; n = os.path.basename(p)
            base = n; n = old['name'] if ours and old.get('base') == n else free(d, n)
            with open(p, 'rb') as f: b = f.read()
            t = os.path.join(d, '.saving')
            try:
                with open(t, 'wb') as f: f.write(b)
                places.swap(t, os.path.join(d, n))
            finally:
                if os.path.exists(t): os.remove(t)
            if ours and old['name'] != n: os.remove(was) # our own older file, for example under an older name
            j['files'][f'{what}.{k}'] = dict(name=n, base=base, sha=hashlib.sha256(b).hexdigest(), key=info['key']); self.keep()
