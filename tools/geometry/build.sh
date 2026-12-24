#!/usr/bin/env bash
# Stage the single-source geometry worker and presets, then build the Discovery tool image.
# Usage: tools/geometry/build.sh <tag>   (e.g. geometry-20261204)
set -euo pipefail
tag="${1:?image tag required, e.g. geometry-20261204}"
: "${ACR_NAME:?target Azure Container Registry name required}"
: "${APPROVED_BASE_IMAGE:?verified base image with sha256 digest required}"
if [[ ! "$APPROVED_BASE_IMAGE" =~ @sha256:[0-9a-f]{64}$ ]]; then
  echo "APPROVED_BASE_IMAGE must be pinned by digest" >&2
  exit 1
fi
root="$(cd "$(dirname "$0")/../.." && pwd)"
stage="$(mktemp -d)"
trap 'rm -rf "$stage"' EXIT
cp "$root/tools/geometry/Dockerfile" "$root/tools/geometry/run_geometry.py" "$stage/"
cp "$root/src/postech_lab/geometry.py" "$stage/"
cp -R "$root/scenarios/geometry-mwt/presets" "$stage/presets"
docker build --platform linux/amd64 \
  --build-arg APPROVED_BASE_IMAGE="$APPROVED_BASE_IMAGE" \
  -t "${ACR_NAME}.azurecr.io/discovery-lab:${tag}" "$stage"
