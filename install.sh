#!/bin/sh
# Mac installer. Safe to run again: it updates the app and keeps your data.
cd "$(dirname "$0")" || exit 1
[ "$(uname)" = Darwin ] || { echo "This file is for Mac. On Windows, use the command shown in START HERE."; exit 1; }
PY=""
for p in /opt/homebrew/bin/python3 /usr/local/bin/python3 /Library/Frameworks/Python.framework/Versions/Current/bin/python3; do
  [ -x "$p" ] && "$p" -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null && PY="$p" && break
done
# Apple's own copy only works once its free tools are installed
[ -z "$PY" ] && xcode-select -p >/dev/null 2>&1 && /usr/bin/python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null && PY=/usr/bin/python3
if [ -z "$PY" ]; then
  echo "Job Hunter needs Python, which comes with Apple's free developer tools."
  echo "A window is opening. Click Install, wait for it to finish, then paste the same command again."
  xcode-select --install 2>/dev/null; exit 1
fi
exec "$PY" setup.py
