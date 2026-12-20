#!/usr/bin/env bash
# AI IQ 300 | Linux / macOS
set -euo pipefail
cd "$(dirname "$0")"
mode=${1:-install}
case "$mode" in
  install|--deps-only|--check) ;;
  *) echo "Usage: bash install.sh [--check | --deps-only]"; exit 2 ;;
esac
echo '=== AI IQ 300 | Gereksinimler / Prerequisites ==='
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
pm=none
for p in brew apt-get dnf pacman; do
  if command -v "$p" >/dev/null; then pm=$p; break; fi
done
elevate() {
  if (( EUID == 0 )); then "$@"
  elif command -v sudo >/dev/null; then sudo "$@"
  else echo "[X] sudo required: $*" >&2; return 1; fi
}
updated=0
packages() {
  echo "[+] $pm: $*"
  case "$pm" in
    brew) brew install "$@" ;;
    apt-get)
      if (( !updated )); then elevate apt-get update || return 1; updated=1; fi
      elevate apt-get install -y "$@" ;;
    dnf) elevate dnf install -y "$@" ;;
    pacman) elevate pacman -S --needed --noconfirm "$@" ;;
    *) echo "[X] brew / apt-get / dnf / pacman required"; return 1 ;;
  esac
}
PY=""
find_python() {
  local c
  for c in python3.12 python3 python; do
    if "$c" -I -c 'import sys, venv, ensurepip; sys.exit(sys.version_info[:2] != (3,12))' 2>/dev/null; then
      PY=$c; return 0
    fi
  done
  return 1
}
install_python() {
  case "$pm" in
    brew) packages python@3.12 || true ;;
    apt-get) packages python3.12 python3.12-venv || true ;;
    dnf) packages python3.12 || true ;;
  esac
  find_python && return 0
  # On distributions without a 3.12 package, use an isolated uv installation.
  local uvbin=uv
  if ! command -v uv >/dev/null; then
    case "$pm" in
      apt-get)
        packages python3 python3-venv || return 1
        local base="$HOME/.local/share/aiiq/bootstrap"
        python3 -m venv "$base" || return 1
        "$base/bin/python" -m pip install uv || return 1
        uvbin="$base/bin/uv" ;;
      *) packages uv || return 1 ;;
    esac
  fi
  "$uvbin" python install 3.12
}
node_ready() {
  node -e 'process.exit(Number(process.versions.node.split(".")[0]) >= 20 ? 0 : 1)' >/dev/null 2>&1 &&
    npm --version >/dev/null 2>&1
}
install_node() {
  case "$pm" in
    brew) packages node@22 && export PATH="$(brew --prefix node@22)/bin:$PATH" ;;
    *) packages nodejs npm ;;
  esac
  node_ready && return 0
  # Older distro repositories may still ship Node 18.
  if command -v npm >/dev/null; then
    npm install --prefix "$HOME/.local/share/aiiq/node" --no-audit --no-fund node@22 npm@10
  fi
}
export PATH="$HOME/.local/share/aiiq/node/node_modules/.bin:/opt/homebrew/opt/node@22/bin:/usr/local/opt/node@22/bin:$PATH"
probe() {
  case "$1" in
    python) find_python && "$PY" -V ;;
    node) node_ready && echo "$(node -v) / npm $(npm -v)" ;;
    ffmpeg) ffmpeg -version ;;
    notify) if [[ $(uname) == Darwin ]]; then command -v terminal-notifier
      else command -v notify-send && command -v xdg-open; fi ;;
    *) "$1" --version ;;
  esac
}
install_required() {
  case "$1" in
    python) install_python ;;
    node) install_node ;;
    ffmpeg) if [[ $pm == dnf ]]; then packages ffmpeg-free; else packages ffmpeg; fi ;;
    notify) case "$pm" in  # desktop notifications that open the finished chat
        brew) packages terminal-notifier ;;
        apt-get) packages libnotify-bin xdg-utils ;;
        *) packages libnotify xdg-utils ;;
      esac ;;
    *) packages "$1" ;;
  esac
}
wizard=0
if [[ $mode == install && ${AIIQ_CONSOLE:-0} != 1 && -z ${AIIQ_MODULES:-} && -z ${AIIQ_PROFILE:-} ]] &&
    [[ $(uname) == Darwin || -n ${DISPLAY:-}${WAYLAND_DISPLAY:-} ]]; then
  wizard=1  # the wizard installs node / git / gh / ffmpeg itself, with real progress
fi
tools="python node ffmpeg git gh notify"
(( wizard )) && tools="python"
failed=""
for tool in $tools; do
  if ! probe "$tool" >/dev/null 2>&1 && [[ $mode != --check && ${AIIQ_SKIP_SYSTEM_TOOLS:-0} != 1 ]]; then
    started=$SECONDS
    case "$tool" in
      python) estimate=90 ;; node) estimate=75 ;; ffmpeg) estimate=120 ;;
      git) estimate=80 ;; gh) estimate=40 ;; notify) estimate=15 ;;
    esac
    echo "[+] $tool  |  $pm  |  ETA ~$estimate s"
    install_required "$tool" || echo "[!] $tool / package manager"
    echo "    $tool  |  $((SECONDS-started))s"
    hash -r
  fi
  if probe "$tool" >/dev/null 2>&1; then
    version=$(probe "$tool")
    printf '[OK] %-8s %s\n' "$tool" "${version%%$'\n'*}"
  else
    failed="$failed $tool"
  fi
done
if [[ -n $failed ]]; then
  echo "[X] Eksik veya uyumsuz / Missing or incompatible:$failed (Python 3.12 + venv, Node 20+ + npm, FFmpeg, Git, gh, notify-send / terminal-notifier)"
  exit 1
fi
[[ $mode == install ]] || exit 0
for f in requirements.txt frontend/package.json; do
  if [[ ! -f $f ]]; then echo "[X] Proje dosyasi eksik / Missing project file: $f"; exit 1; fi
done
if [[ ${AIIQ_SKIP_SYSTEM_TOOLS:-0} != 1 ]]; then
  if ! command -v php >/dev/null; then
    case "$pm" in apt-get|dnf) packages php-cli || true ;; *) packages php || true ;; esac
  fi
  command -v composer >/dev/null || packages composer || true
  if [[ $(uname) == Linux ]] && ! compgen -G '/usr/share/fonts/*/DejaVuSans.ttf' >/dev/null &&
      [[ ! -f /usr/share/fonts/truetype/dejavu/DejaVuSans.ttf ]]; then
    case "$pm" in
      apt-get) packages fonts-dejavu-core || true ;;
      dnf) packages dejavu-sans-fonts dejavu-serif-fonts dejavu-sans-mono-fonts || true ;;
      pacman) packages ttf-dejavu || true ;;
    esac
  fi
fi

if [[ -f run.sh ]]; then chmod +x run.sh; fi
export AIIQ_READY=1
if (( wizard )); then
  # Linux package installs need sudo: ask once here, in the terminal, so the wizard can use it
  if [[ $(uname) == Linux ]] && (( EUID != 0 )) && command -v sudo >/dev/null; then sudo -v || true; fi
  exec "$PY" -X utf8 installer.py --wizard
fi
exec "$PY" -X utf8 installer.py
