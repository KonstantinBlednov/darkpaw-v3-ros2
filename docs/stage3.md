# Stage 3 — RViz2 as the robot's screen

Goal: see the LiDAR in RViz2 on the MacBook, live, over Wi-Fi — without a cable and without a
second robot.

Result: reached. The Mac runs RViz2 natively and is a first-class ROS 2 participant; the robot
publishes `/scan` at 10 Hz and the Mac draws it at 31 fps.

![LaserScan in RViz2 on macOS](img/stage3-scan-macos.png)

## What "works" has to mean

A window with a dark viewport proves nothing: RViz2 opens happily while receiving zero messages,
and a `Displays` entry can be red while the window still renders. So the stage was only closed on
evidence from both ends:

| Evidence | Where it was observed |
|---|---|
| `/scan` is published at 10.0 Hz, 360°, 500 rays, `frame_id: base_laser` | robot: `ros2 topic hz /scan`, `ros2 topic echo /scan` |
| A subscriber named `rviz` is attached to `/scan` | robot: `ros2 topic info /scan -v` |
| Points appear in the 3D view, `Scan` status OK, ROS time advancing, 31 fps | Mac: RViz2 window |

## The detour: Docker was the wrong host

The first version of this stage ran RViz2 inside a Docker container (see
[`tools/rviz-mac`](../tools/rviz-mac)) because XQuartz on Apple Silicon refuses GLX contexts from
remote clients, while rendering inside the container with Xvfb + Mesa llvmpipe works fine at
31 fps.

Rendering was never the problem. Discovery was. Measured on the same link with plain UDP sockets,
so the result does not depend on any ROS configuration:

| Path | Delivered |
|---|---|
| Mac → Raspberry Pi, multicast `239.255.0.1:17900` | 5 / 5 |
| Raspberry Pi → Mac, same group and port | 5 / 5 |
| Raspberry Pi → container, `bridge` network | 0 / 5 |
| Raspberry Pi → container, `--net=host` | 0 / 5 |
| Unicast UDP, both directions | 3 / 3 |

Conclusion: the wireless link is fine, multicast crosses it in both directions, and Docker
Desktop for macOS is the only thing dropping packets. Containers run in a Linux VM whose network is
`192.168.65.0/24` behind NAT; `--net=host` joins the VM's namespace, not the Mac's. Docker Desktop
does ship a macOS-only "Enable host networking" setting (`vm.network.hostNetworkingEnabled`), but
it exists so containers can reach the host as `localhost`: after enabling it and restarting the
engine, the container's interface list is unchanged.

The same measurement also killed a false lead: while probing with `ros2 multicast send/receive`
it looks like nothing arrives in either direction, because that tool does not use the port the
test listened on. Plain sockets settled it. **A probe that shares the assumptions of the thing it
tests cannot exonerate the network.**

## The solution: native RViz2 via RoboStack

RoboStack publishes ROS 2 Humble as prebuilt `osx-arm64` conda packages
([`tools/ros2-mac`](../tools/ros2-mac)), so the Mac gets a real `rclpy`, a real Fast DDS and a real
RViz2 — no VM in the path. Installation needs no `sudo` and about 2.5 GB.

```bash
export MAMBA_ROOT_PREFIX="$HOME/ros2-mac"
"$MAMBA_ROOT_PREFIX/bin/micromamba" create -y -p "$MAMBA_ROOT_PREFIX/env" \
  -c https://conda.anaconda.org/robostack-humble -c conda-forge \
  ros-humble-rviz2 ros-humble-ros2cli ros-humble-tf2-tools

export ROS_DOMAIN_ID=42 ROS_LOCALHOST_ONLY=0
"$MAMBA_ROOT_PREFIX/bin/micromamba" run -p "$MAMBA_ROOT_PREFIX/env" \
  rviz2 -d config/rviz/scan.rviz
```

Discovery then works because both machines are ordinary participants of the same domain:

```
Mac:     /scan, /tf_static, /rosout, /parameter_events
Robot:   /scan  ← Subscription count: 1, node "rviz"
```

## Findings worth keeping

1. **`ROS_DOMAIN_ID` is not inherited by `ssh`.** `ssh pi 'ros2 launch ...'` runs a
   non-interactive shell that does not read `~/.bashrc`, so the node started on domain 0 while
   every diagnostic command ran on domain 42. The symptom is a perfectly healthy publisher that
   nobody can see. Always export the domain explicitly in remote commands, or put it in the launch
   file.
2. **A process name is truncated to 15 characters in the kernel.** `pgrep ldlidar_stl_ros2_node`
   reported "no such process" while the node was running; `pgrep -af` found it. The earlier
   conclusion "the driver died" was wrong.
3. **A screenshot may be a lie.** macOS returns a wallpaper-only image to `screencapture` when the
   caller lacks Screen Recording permission. Two identical "empty desktop" files looked like proof
   that RViz2 had no window.
4. **Fix the frame for the stage.** With only the LiDAR driver running there is no `map` and no
   `base_link`→`map` transform, so `Fixed Frame` must be `base_laser`. Otherwise every display is
   red for a reason that has nothing to do with the data.

## Files

- `config/rviz/scan.rviz` — LaserScan display, `Fixed Frame: base_laser`, top-down view
- `tools/ros2-mac/` — native install and `run-rviz.sh`
- `tools/rviz-mac/` — the Docker route, kept as the record of the rendering work
- `docs/img/stage3-scan-macos.png` — the proof above

## What this unlocks

Stage 4 needs RViz2 for `slam_toolbox` (map building while driving) and stage 5 needs it for Nav2
goal placement — both interactive. With a native participant on the Mac, the robot keeps the CPU
it has, and the two machines only exchange DDS traffic.
