"""Keeps Job Hunter running in the background, and starts it with the computer when that is switched on."""
import os, plistlib, subprocess, sys
from . import places
MAC, WIN = sys.platform == 'darwin', os.name == 'nt'
PLIST = os.path.expanduser(f'~/Library/LaunchAgents/{places.LABEL}.plist')
KEY = r'Software\Microsoft\Windows\CurrentVersion\Run'

def _python():
    if not WIN: return sys.executable
    quiet = os.path.join(os.path.dirname(sys.executable), 'pythonw.exe') # no black window
    return quiet if os.path.exists(quiet) else sys.executable
def _command(): return [_python(), os.path.join(places.HOME, 'run.py')]
def _ctl(*a): return subprocess.run(['/bin/launchctl', *a], capture_output=True, text=True)
def _plist():
    os.makedirs(os.path.dirname(PLIST), exist_ok=True); log = os.path.join(places.LOGS, 'job-hunter.log')
    d = dict(Label=places.LABEL, ProgramArguments=_command(), RunAtLoad=True, KeepAlive=True, ProcessType='Background', StandardOutPath=log, StandardErrorPath=log)
    env = {k: v for k, v in os.environ.items() if k.startswith('JOBHUNTER_')}
    if env: d['EnvironmentVariables'] = env
    with open(PLIST, 'wb') as f: plistlib.dump(d, f)

def autostart(): return places.settings().get('autostart', True)
def set_autostart(on, save=True):
    """Only decides what happens at the next login. The copy running now keeps running."""
    if MAC:
        if on: _plist()
        elif os.path.exists(PLIST): os.remove(PLIST)
    elif WIN:
        import winreg
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, KEY) as k:
            if on: winreg.SetValueEx(k, places.LABEL, 0, winreg.REG_SZ, subprocess.list2cmdline(_command()))
            else:
                try: winreg.DeleteValue(k, places.LABEL)
                except FileNotFoundError: pass
    else: raise RuntimeError('Only Mac and Windows are supported so far.')
    if save: places.settings(autostart=on)
def stop():
    if MAC:
        _ctl('bootout', f'gui/{os.getuid()}/{places.LABEL}')
        import time
        for _ in range(50):
            if _ctl('print', f'gui/{os.getuid()}/{places.LABEL}').returncode: return
            time.sleep(.2)
    elif WIN:
        pid = places.read(os.path.join(places.RUN, 'server.json'), {}).get('pid')
        # only ever ends the process that is really our own server
        if pid and 'run.py' in subprocess.run(['powershell', '-NoProfile', '-Command', f'(Get-CimInstance Win32_Process -Filter "ProcessId={int(pid)}").CommandLine'], capture_output=True, text=True).stdout: subprocess.run(['taskkill', '/PID', str(int(pid)), '/F'], capture_output=True)
def start():
    on = autostart()
    if MAC:
        _plist(); r = _ctl('bootstrap', f'gui/{os.getuid()}', PLIST)
        if r.returncode: raise RuntimeError('macOS would not start Job Hunter: ' + (r.stderr or r.stdout).strip())
        if not on: os.remove(PLIST)
    elif WIN:
        subprocess.Popen(_command(), creationflags=0x8 | 0x200, cwd=places.HOME, close_fds=True, stdin=-3, stdout=-3, stderr=-3); set_autostart(on)
    else: raise RuntimeError('Only Mac and Windows are supported so far.')
def remove():
    set_autostart(False, save=False); stop() # the choice itself is kept, in case it is installed again
