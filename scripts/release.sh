#!/usr/bin/env bash
set -euo pipefail

# Publishes the images to Uremot's registry, for the architecture of this machine. Each image goes out after the one it
# builds on. The release workflow runs this on an x86-64 and on an arm64 machine: a version holds both.
#
# A published version never changes. If a run stops half way, run it again: what is already published stays as it is. Such
# an image gets no package list in the second run, because this machine built it again and may have newer packages. Its
# list is the one from the first run.
#
# Usage: scripts/release.sh --version X.Y.Z --packages <dir> [--app <images>] [--api-origin <url>] [--dry-run]
#        scripts/release.sh --version X.Y.Z --packages <dir> [--app <images>] --check-lists
#
#   --version      the version, which every `ARG BASE_IMAGE=` line must already name (scripts/set-version.sh)
#   --packages     where each image's list of Debian packages goes, packages-<image>-<version>-<arch>.txt. Keep them:
#                  they name the sources behind the GPL programs in that version.
#   --app          comma-separated. Default: every image. An image whose parent isn't in the list builds on the parent
#                  version that its Dockerfile names.
#   --api-origin   default: https://api.uremot.com
#   --dry-run      print the plan and publish nothing
#   --check-lists  publish nothing. Fail unless <dir> has the list of every image, for each architecture it is for.
#
# UREMOT_AGENT_KEY is a key of the organization that owns the images. Only `uremot publish` reads it.
# UREMOT_BIN is the `uremot` to publish with. Default: the newest released one, downloaded and checked.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=lib/images.sh
. "$ROOT_DIR/scripts/lib/images.sh"
# shellcheck source=lib/client-programs.sh
. "$ROOT_DIR/scripts/lib/client-programs.sh"

VERSION="" PACKAGES="" IMAGES="" DRY_RUN=false CHECK_LISTS=false API_ORIGIN=https://api.uremot.com
while [[ $# -gt 0 ]]; do
    case "$1" in
        --version) VERSION="$2"; shift 2 ;;
        --packages) PACKAGES="$2"; shift 2 ;;
        --app) IMAGES="${2//,/ }"; shift 2 ;;
        --api-origin) API_ORIGIN="${2%/}"; shift 2 ;;
        --dry-run) DRY_RUN=true; shift ;;
        --check-lists) CHECK_LISTS=true; shift ;;
        *) echo "Unknown option: $1 (see the header of this script)" >&2; exit 1 ;;
    esac
done

main() {
    local arch image images=""
    case "$(uname -m)" in
        x86_64) arch=amd64 ;;
        aarch64) arch=arm64 ;;
        *) fail "this machine is $(uname -m); images are for x86_64 and aarch64" ;;
    esac
    [[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || fail "--version must be X.Y.Z"

    # shellcheck disable=SC2086
    ORDERED=$(parents_first ${IMAGES:-base desktop-base $ALL_APPS})
    IMAGES=$ORDERED
    if [ "$CHECK_LISTS" = true ]; then
        check_lists
        exit 0
    fi
    for image in $IMAGES; do
        check_plan "$image"
        if supports "$image" "$arch"; then
            images="$images $image"
        else
            echo "[release] skip $image, which is not for $arch"
        fi
    done
    for image in $images; do echo "[release] publish $image $VERSION for $arch"; done
    [ "$DRY_RUN" = false ] || exit 0

    [ -n "$PACKAGES" ] || fail "--packages is missing"
    [ -n "${UREMOT_AGENT_KEY:-}" ] || fail "UREMOT_AGENT_KEY is not set"
    WORK=$(mktemp -d)
    trap 'rm -rf "$WORK"' EXIT
    mkdir -p "$PACKAGES"
    if [ -z "${UREMOT_BIN:-}" ]; then
        fetch_client_programs "$WORK" "$arch"
        UREMOT_BIN="$WORK/$arch.programs/current/bin/uremot"
    fi
    set_modes
    for image in $images; do
        publish "$image" "$arch"
    done
}

fail() {
    echo "ERROR: $*" >&2
    exit 1
}

# The given images, each after the one it builds on when that one is given too.
parents_first() {
    local waiting="$*" ordered="" later image parent
    while [ -n "$waiting" ]; do
        later=""
        for image in $waiting; do
            [ -f "$ROOT_DIR/$(dockerfile_for "$image")" ] || fail "no image '$image' in images/"
            parent=""
            [ "$image" = base ] || parent=$(parent_of "$image") || exit 1
            if [ -n "$parent" ] && [[ " $waiting " == *" $parent "* && " $ordered " != *" $parent "* ]]; then
                later="$later $image"
            else
                ordered="$ordered $image"
            fi
        done
        [ "$later" != "$waiting" ] || fail "these images build on each other in a circle:$later"
        waiting=$later
    done
    echo "${ordered# }"
}

# Stops before the first publish when an image would build on something else than this run's parent, or when its catalog
# text is unusable.
check_plan() {
    local image="$1" parent named ancestor gap=""
    catalog_args "$image" >/dev/null || fail "images/$image/catalog.json is not valid"
    [ "$image" != base ] || return 0
    parent=$(parent_of "$image")
    if [[ " $IMAGES " == *" $parent "* ]]; then
        named=$(sed -n 's/^ARG BASE_IMAGE=.*://p' "$ROOT_DIR/$(dockerfile_for "$image")" | head -1)
        [ "$named" = "$VERSION" ] || fail "images/$image/Dockerfile builds on $parent $named. Run scripts/set-version.sh $VERSION and commit."
        return 0
    fi
    # Building on an older parent while this run replaces that parent's own parent would leave the change out
    ancestor=$parent
    while [ "$ancestor" != base ]; do
        gap="$gap $ancestor"
        ancestor=$(parent_of "$ancestor")
        [[ " $IMAGES " != *" $ancestor "* ]] || fail "$image needs$gap too, to be built on this run's $ancestor"
    done
}

# The options of `uremot publish` that an image's catalog.json stands for, one per line.
catalog_args() {
    jq -er '
        def text: if type == "string" and test("\\S") and (test("[\\x00\\r\\n]") | not) then .
            else error("expected one line of text") end;
        def name: text | if test("[:=\\s]") then error("not a name: \(.)") else . end;
        "--kind", (.kind // "desk" | text), "--display-name", (.display_name | text), "--description", (.description | text),
        ((.optional_variables // [])[] | (.env_key | name) as $key |
            "--optional-variable", (if .name then "\($key):\(.name | name)" else $key end),
            "--variable-description", "\($key):\(.description | text)")
    ' "$ROOT_DIR/images/$1/catalog.json"
}

publish() {
    local image="$1" arch="$2" args=() log="$WORK/publish.log" attempt
    mapfile -t args < <(catalog_args "$image")
    [ ! -f "$ROOT_DIR/images/$image/UREMOT.md" ] || args+=(--instructions "$ROOT_DIR/images/$image/UREMOT.md")
    # Twice, because the other architecture may be creating the same version at this moment
    for attempt in 1 2; do
        echo "::group::Publish $image $VERSION for $arch"
        if "$UREMOT_BIN" publish --api-origin "$API_ORIGIN" --context "$ROOT_DIR" --file "$(dockerfile_for "$image")" \
            --name "$image" --version "$VERSION" "${args[@]}" 2>&1 | tee "$log"; then
            echo "::endgroup::"
            echo "[release] published $image $VERSION for $arch"
            packages "$image" "$arch"
            return
        fi
        echo "::endgroup::"
        if grep -q '(artifact_exists)' "$log"; then
            echo "[release] $image $VERSION for $arch was already published, and stays as it is, with its first package list"
            return
        fi
        echo "[release] $image was not published, attempt $attempt of 2"
        [ "$attempt" = 2 ] || sleep 10
    done
    fail "$image was not published"
}

# The Debian source packages of the image just published, which its Dockerfile wrote into it. It tries three times: no
# later run can read them.
packages() {
    local reference attempt list="$PACKAGES/packages-$1-$VERSION-$2.txt"
    reference=$(docker image ls --format '{{.Repository}}:{{.Tag}}' --filter "reference=*/*/$1:$VERSION-$(uname -m)" | head -1)
    [ -n "$reference" ] || fail "this engine has no $1 $VERSION after publishing it"
    for attempt in 1 2 3; do
        if docker run --rm --network none --entrypoint cat "$reference" /usr/share/uremot/packages.txt >"$list" &&
            [ -s "$list" ]; then
            return
        fi
        [ "$attempt" = 3 ] || sleep 2
    done
    rm -f "$list"
    fail "$1 $VERSION for $2 is published, but its package list could not be read"
}

check_lists() {
    local image arch missing=""
    [ -n "$PACKAGES" ] || fail "--packages is missing"
    for image in $IMAGES; do
        for arch in amd64 arm64; do
            ! supports "$image" "$arch" || [ -s "$PACKAGES/packages-$image-$VERSION-$arch.txt" ] ||
                missing="$missing packages-$image-$VERSION-$arch.txt"
        done
    done
    [ -z "$missing" ] || fail "missing:$missing. See CONTRIBUTING.md, \"Releases\"."
    echo "[release] the package list of every image is there"
}

main
