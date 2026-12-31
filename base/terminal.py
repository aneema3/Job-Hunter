"""Buttons that open the terminal and run a command. Only commands registered in code can run; a page sends a name, never a command."""
import os, shlex, subprocess, sys, time
from . import places
WIN = os.name == 'nt'
COMMANDS = {}
def register(name, title, explain, mac, win):
    """mac: shell text. win: cmd text. explain: one plain sentence shown before it runs."""
    assert name.replace('-', '').isalnum() and name not in COMMANDS, name
    COMMANDS[name] = dict(title=title, explain=explain, mac=mac, win=win)
def text(name): return COMMANDS[name]['win' if WIN else 'mac']
def public(): return {n: dict(title=c['title'], explain=c['explain'], command=text(n)) for n, c in COMMANDS.items()}
def _done(name): return os.path.join(places.RUN, name + '.done')
def script(name):
    c = COMMANDS[name]; done = _done(name)
    if WIN: return f'@echo off\r\ntitle Job Hunter\r\necho Job Hunter: {c["title"]}\r\necho.\r\nset "PATH=%USERPROFILE%\\.local\\bin;%LOCALAPPDATA%\\Programs\\OpenAI\\Codex\\bin;%APPDATA%\\npm;%PATH%"\r\ncall {c["win"]}\r\necho %errorlevel%> "{done}"\r\necho.\r\necho Finished. You can close this window.\r\npause\r\n'
    q = shlex.quote
    return f'#!/bin/sh\nclear\nprintf "%s\\n\\n" {q("Job Hunter: " + c["title"])}\nexport PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"\n(\n{c["mac"]}\n)\ncode=$?\n[ -d {q(places.RUN)} ] && echo $code > {q(done)}\nprintf "\\n%s\\n" "Finished. You can close this window."\n'
def run(name):
    if name not in COMMANDS: raise KeyError(name)
    p = os.path.join(places.RUN, name + ('.cmd' if WIN else '.command'))
    if os.path.exists(_done(name)): os.remove(_done(name))
    with open(p, 'w', encoding='utf-8', newline='') as f: f.write(script(name))
    os.chmod(p, 0o700)
    if WIN: subprocess.Popen(['cmd', '/c', 'start', '', p])
    else: subprocess.run(['/usr/bin/open', '-a', 'Terminal', p], check=True, capture_output=True, timeout=20)
def result(name):
    """None while it runs, then its exit code (0 means it worked)."""
    if name not in COMMANDS: raise KeyError(name)
    try:
        with open(_done(name)) as f: return int(f.read().strip() or 1)
    except (FileNotFoundError, ValueError): return None
