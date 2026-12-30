# Debian resets PATH in /etc/profile. Restore the App's path before the
# desk user's own login profile runs. Root keeps its separate system path.
if [ -n "${UREMOT_DESK_PATH:-}" ] && [ "$(/usr/bin/id -u)" -gt 0 ]; then
    export PATH="$UREMOT_DESK_PATH"
fi
