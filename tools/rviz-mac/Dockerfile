# RViz2 on macOS: ROS 2 Humble in a container, screen delivered over VNC.
#
# Base image is the official `ros:humble` (ros-base) tag, which is published for
# linux/arm64. The `osrf/ros:humble-desktop` tag used by most macOS guides is
# amd64-only, so on an Apple Silicon Mac it would run under emulation.
#
# RViz2 needs an OpenGL context, and XQuartz refuses GLX contexts from remote
# clients on Apple Silicon ("BadValue ... X_GLXCreateNewContext"). So the
# rendering stays inside the container: Xvfb provides a virtual display with
# GLX, Mesa's llvmpipe rasterizes it, and x11vnc ships the pixels to the Mac.
FROM ros:humble

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
        ros-humble-rviz2 \
        ros-humble-rqt \
        ros-humble-tf2-tools \
        ros-humble-topic-tools \
        ros-humble-joint-state-publisher \
        ros-humble-robot-state-publisher \
        ros-humble-xacro \
        libgl1-mesa-dri \
        libglx-mesa0 \
        libgl1 \
        libxext6 \
        libxrender1 \
        mesa-utils \
        xvfb \
        x11vnc \
        openbox \
        xauth \
        x11-apps \
        x11-utils \
        imagemagick \
    && rm -rf /var/lib/apt/lists/*

COPY start.sh /opt/darkpaw/start.sh
# The base image only sources ROS in /ros_entrypoint.sh, which our CMD replaces,
# so make the environment available to every interactive shell as well.
RUN chmod +x /opt/darkpaw/start.sh \
    && echo 'source /opt/ros/humble/setup.bash' >> /root/.bashrc

# There is no GPU inside the container: software rasterizer only.
ENV LIBGL_ALWAYS_SOFTWARE=1 \
    ROS_DOMAIN_ID=42 \
    ROS_LOCALHOST_ONLY=0

WORKDIR /workspace
EXPOSE 5900
CMD ["/opt/darkpaw/start.sh"]
