#!/bin/bash
# Drives a built ekg in tmux and prints its screen, so a change can be checked on a live cluster.
#   dev/drive.sh BINARY COLSxROWS KEY...
# A KEY is a tmux key name (Enter, Escape, C-d, S-Right), or `=text` to type text, `~0.3` to wait
# that many seconds, `@` to print the screen, or `@FILE.png` for a picture of it. KUBECONFIG picks the cluster.
set -u
bin=$(realpath "$1"); IFS=x read -r cols rows <<<"$2"; shift 2
s="ekg-drive-$$"
trap 'tmux kill-session -t "$s" 2>/dev/null' EXIT
# MONO=1 shows what a terminal without colours gets.
look='-u NO_COLOR'; [ -n "${MONO:-}" ] && look='NO_COLOR=1'
# LIGHT=1 is a terminal with a light ground, which tells so when asked.
ground='default'; [ -n "${LIGHT:-}" ] && ground='fg=#1f2430,bg=#ffffff'
tmux new-session -d -s "$s" -x "$cols" -y "$rows" "env $look COLORTERM=truecolor TERM=tmux-256color K9S_CONFIG_DIR='${K9S_CONFIG_DIR:-}' KUBECONFIG='$KUBECONFIG' '$bin'; echo EXIT \$?; sleep 30" \; set -w window-style "$ground"
sleep "${WARM:-0.5}"
for k in "$@"; do
  case "$k" in
    @) echo "--------"; tmux capture-pane -p -t "$s" ;;
    @*) tmux capture-pane -N -e -p -t "$s" | python3 "$(dirname "$0")/shot.py" "${k:1}" "$cols" "$rows" ;;
    ~*) sleep "${k:1}" ;;
    =*) tmux send-keys -t "$s" -l -- "${k:1}"; sleep 0.05 ;;
    *) tmux send-keys -t "$s" "$k"; sleep 0.08 ;;
  esac
done
