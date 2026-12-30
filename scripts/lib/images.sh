# shellcheck shell=bash
# What images/ holds and how they build on each other. The scripts that source this set ROOT_DIR to the repository.

# Every image with a guide for agents, UREMOT.md, is an App. The others are what Apps build on.
# shellcheck disable=SC2034 # read by the scripts that source this
ALL_APPS="$(cd "$ROOT_DIR/images" && ls -d */UREMOT.md | sed 's#/.*##' | tr '\n' ' ')"

# An image's Dockerfile, from the repository root.
dockerfile_for() {
    echo "images/$1/Dockerfile"
}

# The image that an image builds on, read from its own `ARG BASE_IMAGE=` line. It fails rather than exits: it is always
# read through `$(...)`, where an exit only ends the substitution.
parent_of() {
    local parent
    parent=$(sed -n -E 's#^ARG BASE_IMAGE=.*/([^/:]+):[^/]*$#\1#p' "$ROOT_DIR/$(dockerfile_for "$1")" | head -1)
    if [ -z "$parent" ]; then
        echo "ERROR: $(dockerfile_for "$1") has no 'ARG BASE_IMAGE=<registry>/uremot/<image>:<version>' line" >&2
        return 1
    fi
    echo "$parent"
}

# The names in an image's ARCHITECTURES file, one per line, without comments. An image with no file is for every
# architecture. The file is for software that exists for one only, such as Android's SDK for Linux.
declared_archs() {
    sed -e 's/#.*//' "$ROOT_DIR/images/$1/ARCHITECTURES" 2>/dev/null | tr -s '[:space:]' '\n' | grep -v '^$' || true
}

# Whether an image is for an architecture.
supports() {
    local declared
    declared=$(declared_archs "$1")
    [ -z "$declared" ] || grep -qx "$2" <<<"$declared"
}

# Gives the files their modes before an image copies them: git keeps only whether a file is executable, and a strict or
# a loose umask would end up in the image.
set_modes() {
    chmod -R u=rwX,go=rX "$ROOT_DIR/images" "$ROOT_DIR/shared"
}
