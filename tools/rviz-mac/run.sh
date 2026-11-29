#!/usr/bin/env bash
# Run the RViz2 container with its virtual desktop published on the Mac's loopback.
#
# Usage:
#   ./run.sh                  # container shell, RViz2 starts on demand
#   IMAGE=my-tag ./run.sh     # use a different image tag
set -euo pipefail

# Docker Desktop's CLI is not always linked into /usr/local/bin.
export PATH="/Applications/Docker.app/Contents/Resources/bin:$PATH"

IMAGE="${IMAGE:-darkpaw-rviz:humble}"
NAME="${NAME:-darkpaw_rviz}"
WORKSPACE="${WORKSPACE:-$HOME/darkpaw_ws}"

mkdir -p "$WORKSPACE"

echo "VNC desktop published on 127.0.0.1:5900."
echo "On the Mac:  open vnc://127.0.0.1:5900"
echo "Inside the container, once connected:  rviz2"
echo

exec docker run -it --rm \
  --name "$NAME" \
  -p 127.0.0.1:5900:5900 \
  -v "$WORKSPACE":/workspace \
  "$IMAGE"
