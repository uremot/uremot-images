#!/usr/bin/env bash
set -euo pipefail

# Writes the version of a coming release wherever an image of ours is named: in the Dockerfiles, the example and the
# README. Commit the result, then tag that commit v<version>.
#
# Usage: scripts/set-version.sh X.Y.Z

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VERSION="${1:-}"
if ! [[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    echo "Usage: $0 X.Y.Z" >&2
    exit 1
fi
cd "$ROOT_DIR"
sed -i -E "s#(registry[^ ]*/uremot/[a-z-]+):[0-9]+\.[0-9]+\.[0-9]+#\1:$VERSION#" images/*/Dockerfile examples/*/Dockerfile README.md
grep -E 'registry[^ ]*/uremot/' images/*/Dockerfile examples/*/Dockerfile README.md
