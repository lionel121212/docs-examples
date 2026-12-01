#!/usr/bin/env bash
# Drive the real Blender GUI on the virtual display.
#   gui.sh start                 start Xvfb (:99) and Blender --factory-startup
#   gui.sh shot NAME             full-screen PNG to $SHOTS/NAME.png (view it with Read)
#   gui.sh click X Y             left click at screen pixel X,Y
#   gui.sh rclick X Y            right click
#   gui.sh dclick X Y            double click
#   gui.sh move X Y              move mouse (hover, to make a viewport active)
#   gui.sh key KEYS              xdotool key syntax, e.g. "ctrl+s", "Tab", "n"
#   gui.sh type TEXT             type text into the focused field
#   gui.sh drag X1 Y1 X2 Y2      drag with left button
#   gui.sh scroll X Y N          scroll N notches (positive = up/zoom in)
#   gui.sh stop                  quit Blender and Xvfb
set -e
export DISPLAY=:99
SHOTS="${SHOTS:-/root/blender-skill-work/gui-shots}"
mkdir -p "$SHOTS"
cmd="$1"; shift || true
case "$cmd" in
  start)
    pgrep -x Xvfb >/dev/null || (Xvfb :99 -screen 0 1600x1000x24 -nolisten tcp >/tmp/xvfb.log 2>&1 &)
    sleep 2
    pgrep -x blender >/dev/null || (blender --factory-startup >/tmp/blender-gui.log 2>&1 &)
    sleep 15 ;;
  shot)  import -window root "$SHOTS/$1.png"; echo "$SHOTS/$1.png" ;;
  click) xdotool mousemove "$1" "$2"; sleep 0.25; xdotool click 1 ;;  # hover first: Blender ignores a click that arrives with the move
  rclick) xdotool mousemove "$1" "$2"; sleep 0.25; xdotool click 3 ;;
  dclick) xdotool mousemove "$1" "$2"; sleep 0.25; xdotool click --repeat 2 --delay 120 1 ;;
  move)  xdotool mousemove "$1" "$2" ;;
  key)   xdotool key --delay 80 "$@" ;;
  type)  xdotool type --delay 40 -- "$*" ;;
  drag)  xdotool mousemove "$1" "$2" mousedown 1 mousemove --sync "$3" "$4" mouseup 1 ;;
  scroll) xdotool mousemove "$1" "$2"; for i in $(seq 1 "$3"); do xdotool click 4; done ;;
  stop)  pkill -x blender || true; pkill -x Xvfb || true ;;
  *) sed -n '2,15p' "$0"; exit 1 ;;
esac
