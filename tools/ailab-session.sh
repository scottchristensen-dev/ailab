#!/usr/bin/env bash
# 🛠 Improve the Lab (2026-11-26): open a Claude Code session in ~/ailab on gandalf's screen.
#   ailab-session.sh [PROMPT_FILE]     PROMPT_FILE = the starter the Lab wrote; none = a fresh starter (Claude asks you)
#   ailab-session.sh --inner FILE      (used inside the terminal — runs claude with the starter typed in)
# Exit: 0 opened · 3 no claude · 4 no desktop · 5 no terminal program. Log: ~/.config/ailab/improve.log
set -u
export PATH="$HOME/.npm-global/bin:$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin"
LAB="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
LOG="$HOME/.config/ailab/improve.log"; mkdir -p "$(dirname "$LOG")"
say() { printf '%s %s\n' "$(date '+%F %T')" "$*" >>"$LOG"; }

if [ "${1:-}" = "--inner" ]; then
  cd "$LAB" || exit 1
  printf '\n🛠  Improve the AI Lab — Claude Code in %s\n    Starter: %s\n\n' "$LAB" "${2:-none}"
  if [ -n "${2:-}" ] && [ -f "$2" ]; then claude "$(cat "$2")"; else claude; fi
  printf '\nSession ended. Press Enter to close this window.'; read -r _
  exit 0
fi

PF="${1:-}"
if [ -z "$PF" ]; then                                   # desktop icon: the Lab writes a fresh starter (no ask yet)
  PF="$(cd "$LAB" && python3 -m ailab improve-prompt 2>>"$LOG")" || PF=""
fi
command -v claude >/dev/null 2>&1 || { say "no claude on PATH ($PATH)"; notify-send "🛠 Improve the Lab" "Claude Code isn't installed where the Lab can find it." 2>/dev/null; exit 3; }

if [ -z "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then      # started by the Lab service: borrow the desktop's settings
  while IFS= read -r line; do
    case "$line" in DISPLAY=*|XAUTHORITY=*|WAYLAND_DISPLAY=*|DBUS_SESSION_BUS_ADDRESS=*|XDG_RUNTIME_DIR=*) export "${line?}";; esac
  done < <(systemctl --user show-environment 2>/dev/null)
  [ -z "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ] && [ -S /tmp/.X11-unix/X0 ] && export DISPLAY=:0
  [ -z "${XAUTHORITY:-}" ] && [ -f "$HOME/.Xauthority" ] && export XAUTHORITY="$HOME/.Xauthority"
fi
[ -z "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ] && { say "no desktop found"; exit 4; }

ME="$(readlink -f "$0")"
for t in gnome-terminal mate-terminal xfce4-terminal konsole x-terminal-emulator xterm; do
  command -v "$t" >/dev/null 2>&1 || continue
  case "$t" in
    gnome-terminal) args=(--title "🛠 Improve the AI Lab" -- bash "$ME" --inner "$PF") ;;
    mate-terminal|xfce4-terminal) args=(--title "🛠 Improve the AI Lab" -x bash "$ME" --inner "$PF") ;;
    *) args=(-e bash "$ME" --inner "$PF") ;;
  esac
  say "open $t starter=$PF DISPLAY=${DISPLAY:-} WAYLAND=${WAYLAND_DISPLAY:-}"
  setsid "$t" "${args[@]}" >>"$LOG" 2>&1 </dev/null &
  sleep 1
  exit 0
done
say "no terminal program"; exit 5
