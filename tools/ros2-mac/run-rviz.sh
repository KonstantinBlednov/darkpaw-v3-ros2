#!/usr/bin/env bash
# Start native RViz2 on macOS against the live robot.
#
# Usage:
#   ./run-rviz.sh                 # LaserScan view, fixed frame base_laser
#   ./run-rviz.sh other.rviz      # any other RViz config
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MAMBA_ROOT_PREFIX="${MAMBA_ROOT_PREFIX:-$HOME/ros2-mac}"
ENV_PREFIX="${ROS_MAC_ENV:-$MAMBA_ROOT_PREFIX/env}"
CONFIG="${1:-$HERE/../../config/rviz/scan.rviz}"

export MAMBA_ROOT_PREFIX
export ROS_DOMAIN_ID="${ROS_DOMAIN_ID:-42}"
export ROS_LOCALHOST_ONLY=0

if [[ ! -x "$MAMBA_ROOT_PREFIX/bin/micromamba" ]]; then
  echo "error: micromamba not found in $MAMBA_ROOT_PREFIX/bin — see README.md" >&2
  exit 1
fi
if [[ ! -d "$ENV_PREFIX" ]]; then
  echo "error: ROS 2 environment not found in $ENV_PREFIX — see README.md" >&2
  exit 1
fi
if [[ ! -f "$CONFIG" ]]; then
  echo "error: RViz config not found: $CONFIG" >&2
  exit 1
fi

echo "ROS_DOMAIN_ID=$ROS_DOMAIN_ID  config=$CONFIG"
exec "$MAMBA_ROOT_PREFIX/bin/micromamba" run -p "$ENV_PREFIX" rviz2 -d "$CONFIG"
