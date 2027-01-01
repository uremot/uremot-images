#!/bin/bash
# Runs in a container of the image, as the desk user. tmux must take our settings, which number the windows from 1,
# while the person has no file of their own, and none of them once there is one.
set -euo pipefail

# The first window's number for a person whose home folder has these files, all of them empty.
first_window() {
    local home file
    home=$(mktemp -d)
    for file in "$@"; do
        install -D /dev/null "$home/$file"
    done
    HOME="$home" XDG_CONFIG_HOME="$home/xdg" TMUX_TMPDIR="$home" tmux start-server \; show-options -gv base-index
}

[ "$(first_window)" = 1 ] || { echo "tmux doesn't take our settings" >&2; exit 1; }
for own in .tmux.conf .config/tmux/tmux.conf xdg/tmux/tmux.conf; do
    [ "$(first_window "$own")" = 0 ] || { echo "tmux takes our settings beside the person's own ~/$own" >&2; exit 1; }
done
