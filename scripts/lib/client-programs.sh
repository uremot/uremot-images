# shellcheck shell=bash
# fetch_client_programs <dir> <amd64|arm64>...
#
# The images hold neither `uremot` nor `uremot-webrtc`; a desk takes both from
# its machine at /opt/uremot. This downloads the newest released client's two
# programs, checks them against the signed release list, and lays them out as
# a machine does, in <dir>/<arch>.programs. Sets CLIENT_VERSION. Fails when
# that client is older than the base's label `uremot.runtime.needs`. Call it
# with `set -e` in force, so not before `||` or in an `if`.

CLIENT_URL="${RELEASES_BASE_URL:-https://releases.uremot.com}/client"
CLIENT_VERSION=""

fetch_client_programs() {
    local dir="$1" lib root list release needs arch catalog programs program name file
    shift
    lib="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    root="$(cd "$lib/../.." && pwd)"
    curl -fsS --max-time 15 -o "$dir/release-list" "$CLIENT_URL/release-list-v1.txt"
    list=$(node "$lib/release-list.mjs" "$dir/release-list" "$lib/uremot-release.pub")
    release=$(jq -c '[.withdrawn[].version] as $gone
        | first(.releases[] | select(.version | IN($gone[]) | not))' <<<"$list")
    if [ -z "$release" ]; then
        echo "ERROR: $CLIENT_URL/release-list-v1.txt offers no client" >&2
        return 1
    fi
    CLIENT_VERSION=$(jq -r .version <<<"$release")
    needs=$(sed -n 's/^LABEL .*uremot\.runtime\.needs="\([^"]*\)".*/\1/p' "$root/images/base/Dockerfile")
    if [ -z "$needs" ] || [ "$(printf '%s\n' "$needs" "$CLIENT_VERSION" | sort -V | head -1)" != "$needs" ]; then
        echo "ERROR: images/base/Dockerfile needs client '$needs'; the newest released one is $CLIENT_VERSION" >&2
        return 1
    fi
    for arch in "$@"; do
        case "$arch" in
            amd64) catalog=x86_64 ;;
            arm64) catalog=aarch64 ;;
            *) echo "ERROR: no client for architecture '$arch'" >&2; return 1 ;;
        esac
        programs="$dir/$arch.programs"
        mkdir -p "$programs/$CLIENT_VERSION/bin"
        ln -s "$CLIENT_VERSION" "$programs/current"
        for program in uremot uremot-webrtc; do
            name="$program-$CLIENT_VERSION-linux-$catalog"
            file="$programs/$CLIENT_VERSION/bin/$program"
            curl -fsS -o "$file" "$CLIENT_URL/releases/v$CLIENT_VERSION/$name"
            sha256sum --check --quiet \
                <<<"$(jq -er --arg name "$name" '.files[] | select(.name == $name) | .sha256' <<<"$release")  $file"
            chmod 755 "$file"
        done
    done
}
