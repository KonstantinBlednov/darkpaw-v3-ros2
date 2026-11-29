#!/usr/bin/env bash
# Start a virtual X server inside the container and expose it over VNC.
#
# The Mac side only receives finished frames: RViz2 renders here, with Mesa's
# software OpenGL, because XQuartz does not accept GLX contexts from a remote
# client on Apple Silicon.
set -e

# The image's /ros_entrypoint.sh is bypassed by our own CMD.
source /opt/ros/humble/setup.bash

DISPLAY_NUM="${DISPLAY_NUM:-1}"
GEOMETRY="${GEOMETRY:-1600x1000x24}"

Xvfb ":${DISPLAY_NUM}" -screen 0 "${GEOMETRY}" +extension GLX +render -noreset >/dev/null 2>&1 &
sleep 1
export DISPLAY=":${DISPLAY_NUM}"

# A window manager is not strictly required, but without one RViz gets no title
# bar and window resizing behaves badly.
openbox >/dev/null 2>&1 &

# VNC password authentication: macOS Screen Sharing connects more reliably to a
# password-protected server than to one offering no authentication at all.
# The port is published on the Mac's loopback only, so this is a local secret.
VNC_PASSWORD="${VNC_PASSWORD:-darkpaw}"
mkdir -p /root/.vnc
x11vnc -storepasswd "$VNC_PASSWORD" /root/.vnc/passwd >/dev/null 2>&1
x11vnc -display ":${DISPLAY_NUM}" -forever -shared \
       -rfbauth /root/.vnc/passwd -rfbport 5900 >/dev/null 2>&1 &
sleep 1

cat <<BANNER
=================================================================
 Virtual desktop is up. On the Mac run:

     open vnc://127.0.0.1:5900

 Screen Sharing asks for a password; the default is: darkpaw
 Start RViz inside this shell:

     rviz2

 A screenshot for documentation can be taken with:

     import -window root /workspace/screenshot.png
=================================================================
BANNER

if [ "$#" -gt 0 ]; then
  exec "$@"
fi
exec bash
