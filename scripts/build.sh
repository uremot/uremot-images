#!/usr/bin/env bash
set -euo pipefail

# Builds the images into this machine's Docker. It pushes nothing.
#
# An image builds on the one that its own `ARG BASE_IMAGE=` line names, and that one is built first. Images whose parents
# are ready build at the same time, each into its own log, which is printed if that build fails.
#
# Usage: scripts/build.sh [--app <apps>] [--version <tag>] [--dry-run]
#
#   --app       comma-separated, such as xfce,chromium. Default: all.
#   --version   a second tag beside `latest`
#   --dry-run   print the plan and build nothing
#
# REGISTRY is the name in front of the tags. Default: uremot, so uremot/xfce:latest.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=lib/images.sh
. "$ROOT_DIR/scripts/lib/images.sh"

REGISTRY="${REGISTRY:-uremot}"

# Parse arguments
APPS=""
VERSION=""
DRY_RUN=false

while [[ $# -gt 0 ]]; do
    case "$1" in
        --app)
            APPS="$2"
            shift 2
            ;;
        --version)
            VERSION="$2"
            shift 2
            ;;
        --dry-run)
            DRY_RUN=true
            shift
            ;;
        *)
            echo "Unknown option: $1" >&2
            echo "Usage: $0 [--app <apps>] [--version <tag>] [--dry-run]" >&2
            exit 1
            ;;
    esac
done

REQUESTED_APPS="$APPS"
APPS="${APPS:-$ALL_APPS}"
APPS="${APPS//,/ }"

# Validate version format
if [ -n "$VERSION" ]; then
    if ! [[ "$VERSION" =~ ^[a-zA-Z0-9][a-zA-Z0-9._-]*$ ]]; then
        echo "ERROR: Invalid version format '$VERSION'. Use alphanumeric, dots, hyphens." >&2
        exit 1
    fi
fi

log() { echo "[build] $*"; }
err() { echo "[build] ERROR: $*" >&2; }

# Tag generation
tag() {
    local name="$1"
    local ver="$2"  # "latest" or version string

    echo "${REGISTRY}/${name}:${ver}"
}

# The requested apps plus every image they derive from, parents first, so a
# derived app always finds its parent freshly built in this engine.
ordered_with_parents() {
    ORDERED=""
    VISITING=""
    local app
    for app in "$@"; do
        visit_app "$app"
    done
    echo "${ORDERED# }"
}

visit_app() {
    local app="$1" parent
    [[ " $ORDERED " == *" $app "* ]] && return 0
    if [[ " $VISITING " == *" $app "* ]]; then
        err "the apps derive from each other in a cycle:$VISITING $app"
        exit 1
    fi
    VISITING="$VISITING $app"
    # errexit is off inside the `$(ordered_with_parents ...)` this runs in
    parent=$(parent_of "$app") || exit 1
    if [ "$parent" != base ]; then
        if [ ! -f "$ROOT_DIR/$(dockerfile_for "$parent")" ]; then
            err "$app derives from '$parent', which is not in images/"
            exit 1
        fi
        visit_app "$parent"
    fi
    ORDERED="$ORDERED $app"
}

build_arch() {
    local arch=${DOCKER_DEFAULT_PLATFORM:-}
    if [ -z "$arch" ] && [ "$DRY_RUN" != true ]; then
        arch=$(docker info --format '{{.Architecture}}')
    fi
    case "${arch:-$(uname -m)}" in
        linux/amd64|linux/amd64/*|amd64|x86_64) echo amd64 ;;
        linux/arm64|linux/arm64/*|arm64|aarch64) echo arm64 ;;
        *) err "Unknown build platform. Set DOCKER_DEFAULT_PLATFORM to linux/amd64 or linux/arm64."; exit 1 ;;
    esac
}

# A default build should still work on e.g. an ARM laptop when one App's
# Linux toolchain only exists on amd64. Never silently omit an explicit request.
select_supported_apps() {
    local arch="" app selected=""
    for app in $APPS; do
        if [ -n "$(declared_archs "$app")" ]; then
            arch=${arch:-$(build_arch)}
            if ! supports "$app" "$arch"; then
                if [ -n "$REQUESTED_APPS" ]; then
                    err "$app does not support $arch. See images/$app/ARCHITECTURES."
                    exit 1
                fi
                log "Skipping $app on $arch (images/$app/ARCHITECTURES)"
                continue
            fi
        fi
        selected="$selected $app"
    done
    APPS=${selected# }
}

validate_prerequisites() {
    local errors=0

    for app in $APPS; do
        if [ "$app" = base ] || [ ! -f "$ROOT_DIR/$(dockerfile_for "$app")" ]; then
            err "no App '$app': no images/$app/Dockerfile"
            errors=$((errors + 1))
        fi
    done

    if [ $errors -gt 0 ]; then
        exit 1
    fi
}

print_dry_run() {
    log "=== DRY RUN ==="
    log ""
    log "Apps: $APPS"
    log "Version: ${VERSION:-latest only}"
    log ""

    local base_tag
    base_tag=$(tag "base" "latest")
    log "  Base: $base_tag"
    if [ -n "$VERSION" ]; then
        log "  Base: $(tag "base" "$VERSION")"
    fi

    for app in $APPS; do
        local app_tag
        app_tag=$(tag "$app" "latest")
        log "  App:  $app_tag  (Dockerfile: $(dockerfile_for "$app"), from $(tag "$(parent_of "$app")" latest))"
        if [ -n "$VERSION" ]; then
            log "  App:  $(tag "$app" "$VERSION")"
        fi
    done
    log ""

    log "=== END DRY RUN ==="
}

# An image with its tags. An app's ARG is pointed at its parent's local tag.
build_image() {
    local image="$1" args
    args=(--tag "$(tag "$image" latest)")
    [ -z "$VERSION" ] || args+=(--tag "$(tag "$image" "$VERSION")")
    [ "$image" = base ] || args+=(--build-arg "BASE_IMAGE=$(tag "$(parent_of "$image")" latest)")

    log "Building $image: $(tag "$image" latest)"
    docker buildx build "${args[@]}" --load -f "$ROOT_DIR/$(dockerfile_for "$image")" "$ROOT_DIR"
}

# The apps in $APPS, all of those whose parent is built at once, then theirs.
build_apps() {
    local waiting="$APPS" ready later app logs pids failed=""
    logs=$(mktemp -d)
    while [ -n "$waiting" ]; do
        ready="" later="" pids=()
        for app in $waiting; do
            if [[ " $waiting " == *" $(parent_of "$app") "* ]]; then
                later="$later $app"
            else
                ready="$ready $app"
            fi
        done
        log "Building at once:$ready"
        for app in $ready; do
            build_image "$app" >"$logs/$app.log" 2>&1 &
            pids+=("$!")
        done
        for app in $ready; do
            if wait "${pids[0]}"; then
                log "Built $app"
            else
                err "$app failed:"
                cat "$logs/$app.log" >&2
                failed="$failed $app"
            fi
            pids=("${pids[@]:1}")
        done
        if [ -n "$failed" ]; then
            err "failed:$failed"
            return 1
        fi
        waiting="${later# }"
    done
    rm -rf "$logs"
}

main() {
    validate_prerequisites
    select_supported_apps
    # shellcheck disable=SC2086
    APPS=$(ordered_with_parents $APPS)

    # Dry run — print plan and exit
    if [ "$DRY_RUN" = true ]; then
        print_dry_run
        exit 0
    fi

    log "=== Build Starting ==="
    log "Apps: $APPS"
    log "Version: ${VERSION:-latest only}"
    log ""

    set_modes
    build_image base

    build_apps

    log ""
    log "=== Build Complete (images are in this engine only) ==="
}

main "$@"
