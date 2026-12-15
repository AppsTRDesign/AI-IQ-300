#!/bin/bash
# AI IQ 300.app/Contents/MacOS/AI IQ 300: the app bundle's start. The app keeps data/, .venv and node_modules next to
# its files, so the bundle's copy (Contents/Resources/app) goes to ~/Library/Application Support/AI IQ 300 on the
# first start and after every update (data/, chat/, workspace/, .venv stay). Setup and the app run in Terminal so
# their messages (Homebrew, Python 3.12) stay visible; the setup wizard and the app open in the browser.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/../Resources/app" && pwd)"
APP="$HOME/Library/Application Support/AI IQ 300"
want=$(cat "$HERE/VERSION" 2>/dev/null || echo 0)
have=$(cat "$APP/VERSION" 2>/dev/null || echo none)
if [ "$want" != "$have" ]; then
  mkdir -p "$APP"
  cp -a "$HERE/." "$APP/"
fi
if [ ! -x "$APP/.venv/bin/python" ] || [ ! -f "$APP/frontend/dist/index.html" ]; then
  step="install.command"
else
  step="run.command"
fi
if [ ! -f "$APP/run.command" ]; then
  printf '#!/usr/bin/env bash\ncd "$(dirname "$0")" && exec bash run.sh\n' > "$APP/run.command"
fi
chmod +x "$APP/install.command" "$APP/run.command" "$APP/install.sh" "$APP/run.sh"
open -a Terminal "$APP/$step"
