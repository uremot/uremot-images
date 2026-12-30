#!/bin/sh
# Feed to /bin/sh as the desk user, inside a disposable, offline desk that has
# done its first start. The argument is the version its machine gave it; none
# for an image on an earlier base, which may bring one of its own.
set -eu
test "$(id -u)" != 0
test -f /etc/uremot/rekey
exe=$(/usr/local/lib/uremot/runtime)
uremot --version
if [ -n "${1:-}" ] && [ "$exe" != "/usr/local/lib/uremot/programs/$1/bin/uremot" ]; then
    echo "Expected the machine's uremot $1; this desk runs $exe" >&2
    exit 1
fi
uremot agent start --native --help >/dev/null
UREMOT_AGENT_NATIVE=true timeout 10 /usr/local/bin/uremot-agent

# The interactive Claude terminal needs both helpers and focus events.
# Wait for the child to run so a command that immediately dies fails here.
dir=$(mktemp -d)
socket=$dir/session
/usr/bin/tmux -f /dev/null -S "$socket" new-session -d -- \
    /usr/bin/setpriv --pdeathsig SIGKILL -- /bin/sh -c 'touch "$1"; exec sleep 15' sh "$dir/ready"
/usr/bin/tmux -S "$socket" set-option -s focus-events on
timeout 5 sh -c 'until test -f "$1"; do sleep 0.1; done' sh "$dir/ready"
test "$(/usr/bin/tmux -S "$socket" show-options -sv focus-events)" = on
/usr/bin/tmux -S "$socket" kill-server
