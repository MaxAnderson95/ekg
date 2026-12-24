#!/bin/bash
# Drives a built ekg in tmux and prints its screen, so a change can be checked on a live cluster.
#   dev/drive.sh BINARY COLSxROWS KEY...
# A KEY is a tmux key name (Enter, Escape, C-d, S-Right), or `=text` to type text, `~0.3` to wait
# that many seconds, or `@` to print the screen. KUBECONFIG picks the cluster.
set -u
bin=$(realpath "$1"); IFS=x read -r cols rows <<<"$2"; shift 2
s="ekg-drive-$$"
trap 'tmux kill-session -t "$s" 2>/dev/null' EXIT
tmux new-session -d -s "$s" -x "$cols" -y "$rows" "K9S_CONFIG_DIR='${K9S_CONFIG_DIR:-}' KUBECONFIG='$KUBECONFIG' '$bin'; echo EXIT \$?; sleep 30"
sleep "${WARM:-0.5}"
for k in "$@"; do
  case "$k" in
    @) echo "--------"; tmux capture-pane -p -t "$s" ;;
    ~*) sleep "${k:1}" ;;
    =*) tmux send-keys -t "$s" -l -- "${k:1}"; sleep 0.05 ;;
    *) tmux send-keys -t "$s" "$k"; sleep 0.08 ;;
  esac
done
