#!/usr/bin/env bash
set -euo pipefail

# Starts a desk of every App image in this machine's Docker, the way a Uremot machine does, and checks that it comes up.
# Run it after build.sh.
#
# Each desk gets the newest released client's programs at /opt/uremot and starts with the image's own command. Then:
#   - every supervised program must run and keep its first process. Without Uremot to answer it, the stream's program
#     `uremot` can't stay up, so it only has to have run, with every GStreamer plugin loading;
#   - the screen must show more than a flat colour;
#   - X must number its keys as today's keyboards do ("evdev"), or a page sees another key for the arrows, Home and
#     Delete;
#   - the desk user must be able to read every settings file, or a browser ignores its policies and says nothing;
#   - the desktop or browser must run in the home folder, where the terminals and file dialogs it opens then start;
#   - no account may have a password: every desk of an image would have the same one, and the images are public;
#   - lib/check-agent-runtime.sh must pass, as the desk user;
#   - the image must have no file of ours in the home folder, where no update would reach it;
#   - after a kill, a second container on the same home folder, as an update makes one, must show the same windows and
#     leave the person's files as they are;
#   - the image's own check.sh must pass, if it has one, in a container of its own.
#
# Usage: scripts/check.sh [--app <apps>] [--out <dir>] [--tag <tag>]
#
#   --app   comma-separated. Default: every App that supports this machine's architecture.
#   --out   where the screenshot and logs of each desk go. Default: a new directory under /tmp, printed at the end.
#   --tag   the images' tag. Default: latest.
#
# REGISTRY is the name in front of the tags, as in build.sh.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LIB="$ROOT_DIR/scripts/lib"
# shellcheck source=lib/images.sh
. "$LIB/images.sh"
# shellcheck source=lib/client-programs.sh
. "$LIB/client-programs.sh"
REGISTRY="${REGISTRY:-uremot}"
# How long a desk may take to come up. A desktop draws in 5 to 15 seconds.
START_LIMIT=120
# How long its programs must then keep their first process.
WATCH=10

APPS=""
OUT=""
TAG=latest
while [[ $# -gt 0 ]]; do
    case "$1" in
        --app) APPS="${2//,/ }"; shift 2 ;;
        --out) OUT="$2"; shift 2 ;;
        --tag) TAG="$2"; shift 2 ;;
        *) echo "Unknown option: $1 (see the header of this script)" >&2; exit 1 ;;
    esac
done

WORK=$(mktemp -d)
RUN_LABEL="uremot.check=$$-$(date +%s)"

cleanup() {
    local desks
    desks=$(docker ps -aq --filter "label=$RUN_LABEL")
    # shellcheck disable=SC2086
    [ -z "$desks" ] || docker rm -f -v $desks >/dev/null
    rm -rf "$WORK"
}
trap cleanup EXIT

main() {
    local arch app pids=() failed=""
    case "$(docker info --format '{{.Architecture}}')" in
        x86_64) arch=amd64 ;;
        aarch64) arch=arm64 ;;
        *) echo "ERROR: unknown engine architecture" >&2; exit 1 ;;
    esac
    if [ -z "$APPS" ]; then
        for app in $ALL_APPS; do
            ! supports "$app" "$arch" || APPS="$APPS $app"
        done
    fi
    OUT="${OUT:-$(mktemp -d /tmp/uremot-check-XXXXXX)}"
    mkdir -p "$OUT"

    fetch_client_programs "$WORK" "$arch"
    echo "[check] desks run client $CLIENT_VERSION"

    for app in $APPS; do
        # set -e holds in a subshell of its own, not in one tested by `if`
        (set -e; check_app "$app" "$WORK/$arch.programs") >"$OUT/$app.txt" 2>&1 &
        pids+=("$!")
    done
    for app in $APPS; do
        if wait "${pids[0]}"; then
            echo "[check] $app: ok, $(tail -1 "$OUT/$app.txt")"
        else
            echo "[check] $app: FAILED"
            sed "s/^/[$app] /" "$OUT/$app.txt"
            failed="$failed $app"
        fi
        pids=("${pids[@]:1}")
    done
    echo "[check] screenshots and logs: $OUT"
    [ -z "$failed" ] || { echo "[check] failed:$failed" >&2; exit 1; }
}

check_app() {
    local app="$1" programs="$2" image desk first last own colours keys unreadable session folder passwords
    image="$REGISTRY/$app:$TAG"
    desk=$(start_desk "$image" "$programs" --volume=/home/uremot)

    first=$(wait_for "$desk" running_programs) || { report "$desk"; return 1; }
    wait_for "$desk" drawn_screen "$app" >/dev/null || { report "$desk"; return 1; }
    sleep "$WATCH"
    last=$(running_programs "$desk") || true
    if [ "$first" != "$last" ]; then
        printf 'A program restarted while the desk came up.\nFirst:\n%s\nThen:\n%s\n' "$first" "$last"
        report "$desk"
        return 1
    fi
    colours=$(drawn_screen "$desk" "$app") || { report "$desk"; return 1; }
    keys=$(docker exec --user uremot "$desk" setxkbmap -query)
    if ! grep -q '^rules: *evdev$' <<<"$keys"; then
        printf 'X does not use the evdev key codes:\n%s\n' "$keys"
        return 1
    fi
    unreadable=$(docker exec --user uremot "$desk" sh -c '
        for dir in /etc/chromium /etc/firefox /etc/firefox-esr /etc/fonts /etc/pulse /etc/uremot; do
            [ ! -e "$dir" ] || find "$dir" ! -type l \( ! -readable -o -type d ! -executable \)
        done')
    if [ -n "$unreadable" ]; then
        printf 'The desk user cannot read:\n%s\n' "$unreadable"
        return 1
    fi
    session=$(docker exec "$desk" sh -c '
        name=$(sed -n "s/^\[program:\(.*\)\]$/\1/p" "$(ls /etc/uremot/supervisord/*.conf |
            grep -E "/(uremot-os|xfce|kde|chromium|firefox)\.conf$")")
        supervisorctl -c /etc/uremot/supervisord.conf pid "$name"')
    folder=$(docker exec --user uremot "$desk" readlink "/proc/$session/cwd")
    if [ "$folder" != /home/uremot ]; then
        echo "The desktop or browser runs in $folder, not in the home folder"
        return 1
    fi
    passwords=$(docker exec --user root "$desk" passwd --status --all | awk '$2 != "L" { print $1 }')
    if [ -n "$passwords" ]; then
        printf 'These accounts have a password, or need none:\n%s\n' "$passwords"
        return 1
    fi
    docker exec -i --user uremot "$desk" /bin/sh -s -- "$CLIENT_VERSION" <"$LIB/check-agent-runtime.sh"
    check_home_folder "$app" "$image" "$programs" "$desk"

    own="$ROOT_DIR/images/$app/check.sh"
    if [ -f "$own" ]; then
        docker run --pull never --rm -i --label "$RUN_LABEL" --user uremot --entrypoint /bin/bash "$image" -s <"$own"
    fi
    echo "screen of $colours colours"
}

# Nothing of ours may be in the home folder, and a start must neither need nor change what is there. The second
# container is the one after an update. The first is killed, so that a browser leaves its lock.
check_home_folder() {
    local app="$1" image="$2" programs="$3" desk="$4" ours windows files
    # KDE writes its look there at its first start anyway, and Chromium reads its file for a new profile only
    if [ "$app" != kde ] && [ "$app" != chromium ]; then
        ours=$(ours_in_home "$image")
        if [ -n "$ours" ]; then
            printf 'No update reaches these files in the home folder. They belong in /etc or /usr/share:\n%s\n' "$ours"
            return 1
        fi
    fi

    windows=$(window_sizes "$desk")
    docker exec --user uremot "$desk" sh -c 'cd /home/uremot &&
        printf "[user]\n\tname = A Person\n" >.gitconfig && echo "# mine" >>.bashrc'
    files=$(persons_files "$desk")
    docker kill "$desk" >/dev/null
    desk=$(start_desk "$image" "$programs" --volumes-from="$desk")
    if ! wait_for "$desk" running_programs >/dev/null || ! wait_for "$desk" has_windows "$windows"; then
        printf 'The second container has other windows. First:\n%s\nSecond:\n%s\n' "$windows" "$(window_sizes "$desk")"
        drawn_screen "$desk" "$app-second" >/dev/null || true
        report "$desk"
        return 1
    fi
    diff <(echo "$files") <(persons_files "$desk") || { echo "A start changed a file of the person"; return 1; }
}

# Starts a desk of an image as a Uremot machine does. The last argument puts its home folder on a volume. The host name
# is always the same, or a browser takes the lock in its profile for another computer's.
start_desk() {
    local desk
    desk=$(docker create --pull never --label "$RUN_LABEL" --shm-size 1g --hostname desk "$3" "$1") &&
        docker cp -q "$2/." "$desk:/opt/uremot" && docker start "$desk" >/dev/null && echo "$desk"
}

# What an image has in the home folder beside empty files and Debian's own.
ours_in_home() {
    docker run --pull never --rm --label "$RUN_LABEL" --entrypoint /bin/sh "$1" -c '
        cd /home/uremot && find . ! -type d ! -empty | while read -r file; do
            cmp -s "$file" "/etc/skel/$file" || echo "$file"
        done'
}

persons_files() {
    docker exec "$1" tail -n +1 /home/uremot/.gitconfig /home/uremot/.bashrc
}

# Their number alone wouldn't do: a browser that can't open its profile shows one window too, a small dialog.
window_sizes() {
    docker exec --user uremot "$1" xdotool search --onlyvisible --name . getwindowgeometry %@ | grep Geometry | sort
}

has_windows() {
    [ "$(window_sizes "$1")" = "$2" ]
}

# Repeats a check of the desk until it holds, for as long as a desk may take.
wait_for() {
    local desk="$1" check="$2" end=$((SECONDS + START_LIMIT))
    shift 2
    until "$check" "$desk" "$@"; do
        if [ "$SECONDS" -ge "$end" ] || [ "$(docker inspect -f '{{.State.Running}}' "$desk")" != true ]; then
            echo "$check: not after $START_LIMIT s" >&2
            return 1
        fi
        sleep 1
    done
}

# Each supervised program with its process, once all of them run. The hook of
# an agent the desk doesn't have has ended, and `uremot` ends without a
# platform: its log shows that its own code ran, and any plugin of GStreamer
# that misses a library.
running_programs() {
    local status log
    status=$(docker exec "$1" supervisorctl -c /etc/uremot/supervisord.conf status 2>/dev/null || true)
    log=$(docker exec "$1" cat /var/log/uremot/uremot.log 2>/dev/null) || return 1
    grep -q 'uremot-webrtc/src/' <<<"$log" || return 1
    ! grep -q 'Failed to load plugin' <<<"$log" || return 1
    grep -q '^uremot-agent .* EXITED' <<<"$status" || return 1
    status=$(grep -v -e '^uremot ' -e '^uremot-agent ' <<<"$status")
    ! grep -qv ' RUNNING ' <<<"$status" || return 1
    awk '{ sub(",", "", $4); print $1, $4 }' <<<"$status"
}

# Takes the screenshot. Prints its number of colours when they are more than a
# flat background's.
drawn_screen() {
    local colours
    colours=$(docker exec -i --user uremot "$1" python3 - <"$LIB/screenshot.py" 2>&1 >"$OUT/$2.png" \
        | tail -n 1) || return 1
    [ "$colours" -ge 16 ] || return 1
    echo "$colours"
}

report() {
    docker exec "$1" supervisorctl -c /etc/uremot/supervisord.conf status || true
    docker logs --tail 40 "$1" 2>&1 || true
    docker exec "$1" sh -c 'tail -n 40 /var/log/uremot/*.log' || true
}

main
