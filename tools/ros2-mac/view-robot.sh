#!/usr/bin/env bash
# Show the DarkPaw model in RViz2 on macOS. No robot and no ROS network needed:
# robot_state_publisher turns the URDF into TF, joint_state_publisher_gui gives
# sliders for the 12 joints, RViz2 draws it.
#
# Usage:
#   ./view-robot.sh                  # repo/urdf/darkpaw.urdf
#   ./view-robot.sh path/to/model.urdf
#
# Notes:
#  * the URDF uses primitive geometry only (boxes, cylinders, spheres), so no
#    mesh paths and no package installation are involved;
#  * this RoboStack env has the ros2 CLI core only, so nodes are started by
#    their binaries in $ENV_PREFIX/lib/<pkg>/<pkg>, not through "ros2 run";
#  * robot_description goes through a temporary params file: the XML contains
#    newlines and quotes, which the "-p name:=value" parser rejects.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"
MAMBA_ROOT_PREFIX="${MAMBA_ROOT_PREFIX:-$HOME/ros2-mac}"
ENV_PREFIX="${ROS_MAC_ENV:-$MAMBA_ROOT_PREFIX/env}"
URDF="${1:-$REPO/urdf/darkpaw.urdf}"
CONFIG="$REPO/config/rviz/robot.rviz"

export MAMBA_ROOT_PREFIX
export ROS_DOMAIN_ID="${ROS_DOMAIN_ID:-42}"
# default: local only. To see the live LiDAR too, start with
#   ROS_LOCALHOST_ONLY=0 ./tools/ros2-mac/view-robot.sh
export ROS_LOCALHOST_ONLY="${ROS_LOCALHOST_ONLY:-1}"

for f in "$MAMBA_ROOT_PREFIX/bin/micromamba" "$URDF" "$CONFIG"; do
  if [[ ! -e "$f" ]]; then
    echo "error: not found: $f" >&2
    exit 1
  fi
done

# macOS mktemp wants the template to END with XXXXXX, so make a directory first
PARAM_DIR="$(mktemp -d "${TMPDIR:-/tmp}/darkpaw.XXXXXX")"
PARAMS="$PARAM_DIR/robot_description.yaml"
trap 'rm -rf "$PARAM_DIR"' EXIT

"$ENV_PREFIX/bin/python3" - "$URDF" "$PARAMS" <<'PY'
import sys, yaml
urdf, out = sys.argv[1], sys.argv[2]
with open(out, "w") as fh:
    yaml.safe_dump({"/**": {"ros__parameters": {"robot_description": open(urdf).read()}}}, fh)
PY

# stop leftovers from a previous run: two robot_state_publishers fight over /tf
pkill -f "$ENV_PREFIX/lib/robot_state_publisher/robot_state_publisher" 2>/dev/null || true
pkill -f "$ENV_PREFIX/lib/joint_state_publisher_gui/joint_state_publisher_gui" 2>/dev/null || true

pids=()
cleanup() { for p in "${pids[@]}"; do kill "$p" 2>/dev/null || true; done; }
trap cleanup EXIT INT TERM

echo "model:  $URDF"
echo "config: $CONFIG"
echo "domain: $ROS_DOMAIN_ID (localhost only)"

"$MAMBA_ROOT_PREFIX/bin/micromamba" run -p "$ENV_PREFIX" \
  "$ENV_PREFIX/lib/robot_state_publisher/robot_state_publisher" \
  --ros-args --params-file "$PARAMS" &
pids+=($!)
sleep 2

"$MAMBA_ROOT_PREFIX/bin/micromamba" run -p "$ENV_PREFIX" \
  "$ENV_PREFIX/lib/joint_state_publisher_gui/joint_state_publisher_gui" \
  --ros-args --params-file "$PARAMS" &
pids+=($!)
sleep 1

"$MAMBA_ROOT_PREFIX/bin/micromamba" run -p "$ENV_PREFIX" rviz2 -d "$CONFIG"
