#!/usr/bin/env bash
# 🧪 AI Lab live test (2026-11-26) — one double-click: restart Hermes's tool service + the Lab SAFELY (waits for running
# work, never kills it), wait until the Lab answers, then open the glowing test walk (#yours=labtest).
#   lab-live-test.sh           opens a terminal and runs the steps there so Scott sees them
#   lab-live-test.sh --inner   the steps themselves
set -uo pipefail
ME="$(readlink -f "$0")"
URL="${AILAB_URL:-http://127.0.0.1:8850}"
if [ "${1:-}" != "--inner" ]; then
  for t in gnome-terminal mate-terminal xfce4-terminal konsole x-terminal-emulator xterm; do
    command -v "$t" >/dev/null 2>&1 || continue
    case "$t" in
      gnome-terminal) exec "$t" --title "🧪 AI Lab live test" -- bash "$ME" --inner ;;
      mate-terminal|xfce4-terminal) exec "$t" --title "🧪 AI Lab live test" -x bash "$ME" --inner ;;
      *) exec "$t" -e bash "$ME" --inner ;;
    esac
  done
  exec bash "$ME" --inner
fi
echo "🧪 AI Lab live test"
echo "1/3 🔄 Restarting Hermes's tools + the Lab (waits for running work — up to 10 min)…"
if ! bash "$HOME/hermes/scripts/safe_restart.sh" hermes-mcp ailab; then
  echo "⚠️ The restart didn't go through 👉 read the lines above, fix, and double-click the icon again."
  read -r -p "Press Enter to close. " _; exit 1
fi
echo "2/3 ⏳ Waiting for the Lab to answer…"
for _ in $(seq 1 60); do
  curl -fsS -m 3 "$URL/api/capture/selfcheck" >/dev/null 2>&1 && break
  sleep 2
done
echo "3/3 👉 Opening the test walk — follow the glowing buttons in the browser."
xdg-open "$URL/#yours=labtest" >/dev/null 2>&1 &
sleep 4
