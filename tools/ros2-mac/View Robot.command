#!/usr/bin/env bash
# Double-click in Finder: shows the DarkPaw model in RViz2.
# Finder starts this as a bash script, so ~/.zshrc is not read: set the network mode here
export ROS_DOMAIN_ID="${ROS_DOMAIN_ID:-42}"
export ROS_LOCALHOST_ONLY=0
cd "$(dirname "$0")/../.." || exit 1
exec ./tools/ros2-mac/view-robot.sh
