#!/bin/bash -e

# The container's command. With arguments it is the wrapper that starts one program of the desk.
#
# One image serves every host, so every GPU step here does nothing when the host lent no device.

# Becomes the given program, under VirtualGL when there is a GPU.
if [[ $# -gt 0 ]]; then
    if compgen -G '/dev/dri/renderD*' >/dev/null || nvidia-smi -L 2>/dev/null | grep -q '^GPU '; then
        exec vglrun "$@"
    fi
    echo "No GPU found, running $1 without VirtualGL"
    exec "$@"
fi

# Container startup mode, as root

# Root looks for commands in root's own directories only: an image's PATH may name one the desk user can write, and
# supervisord hands its PATH to every program. The desk's programs get the image's PATH back as UREMOT_DESK_PATH.
export UREMOT_DESK_PATH="${UREMOT_DESK_PATH:-$PATH}"
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

# Lets the desk user open the devices the host lent: GPU render nodes, and /dev/kvm, where an emulator finds it. A node
# comes with the host's group id, which usually names no group here.
for node in /dev/dri/renderD* /dev/kvm; do
    [[ -e $node ]] || continue
    gid=$(stat -c %g "$node")
    if [[ $gid == 0 ]]; then
        # The desk user must not join root. Safe to change: the node is the container's own copy, not the host's.
        groupadd --force --system host-devices
        chgrp host-devices "$node"
        chmod g+rw "$node"
        gid=$(stat -c %g "$node")
    elif ! getent group "$gid" >/dev/null; then
        groupadd --gid "$gid" "host-$gid"
    fi
    usermod --append --groups "$gid" "$USER"
done

# What a killed desk left behind would stop this start
/usr/bin/clear-x-display "$DISPLAY"
/usr/bin/clear-runtime-dir "$XDG_RUNTIME_DIR"

# Whether an agent that an older `uremot` started on this desk still has its session. Such a desk keeps the older way of
# running it. Read as the desk user, whose files these are.
uses_pane_launcher() {
    # shellcheck disable=SC2016
    /usr/sbin/runuser -u "$USER" -- /bin/sh -c '
        present() { [ -e "$1" ] || [ -L "$1" ]; }
        agent="$HOME/.local/share/uremot/agent"
        state="${XDG_STATE_HOME:-$HOME/.local/state}/uremot/agent"
        for dir in "$agent" "$state"; do
            if [ -L "$dir" ] || [ -L "$dir/supervise" ] ||
                present "$dir/supervise/native.json" || present "$dir/supervise/native.lock"; then
                exit 1
            fi
        done
        present "$agent/start.json"
    '
}

if [[ ! -v UREMOT_AGENT_NATIVE && ! -v UREMOT_AGENT_NATIVE_CODEX ]] && ! uses_pane_launcher; then
    export UREMOT_AGENT_NATIVE=true
fi

# This image has neither `uremot` nor `uremot-webrtc`. The first start takes both from the machine, and there is no desk
# without them. A later start takes a newer version when the machine offers one. If that fails, the desk starts anyway.
if ! /usr/local/lib/uremot/runtime >/dev/null; then
    /usr/local/lib/uremot/updater --at-start </dev/null || true
    /usr/local/lib/uremot/runtime >/dev/null || {
        echo "This desk's machine gave it no Uremot programs. Update Uremot on the machine, then start the desk again."
        exit 1
    }
elif [ -e /opt/uremot/desk-programs.json ] || [ -e /usr/local/lib/uremot/programs/trial ]; then
    /usr/bin/timeout -k 2 20 /usr/local/lib/uremot/updater --at-start </dev/null ||
        echo "The desk updater's step at this start did not end well; starting as selected"
fi

# Start all services
exec /usr/bin/supervisord -c /etc/uremot/supervisord.conf
