#!/usr/bin/env bash
# Stage the single-source geometry worker and presets, then build the Discovery tool image.
# Usage: tools/geometry/build.sh <tag>   (e.g. geometry-20261204)
set -euo pipefail
tag="${1:?image tag required, e.g. geometry-20261204}"
root="$(cd "$(dirname "$0")/../.." && pwd)"
stage="$(mktemp -d)"
trap 'rm -rf "$stage"' EXIT
cp "$root/tools/geometry/Dockerfile" "$root/tools/geometry/run_geometry.py" "$stage/"
cp "$root/src/postech_lab/geometry.py" "$stage/"
cp -R "$root/scenarios/geometry-mwt/presets" "$stage/presets"
docker build --platform linux/amd64 \
  -t "acrdiscovery462649swc.azurecr.io/postech-materials-md:${tag}" "$stage"
