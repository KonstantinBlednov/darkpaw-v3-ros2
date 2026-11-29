# RViz2 on macOS, natively (RoboStack)

The Mac is the visualization host: the robot publishes, the Mac renders. This directory makes
the Mac a **real participant** of the ROS 2 graph, so `/scan`, `/tf`, `/map` and `/cmd_vel` cross
the Wi-Fi with plain DDS and no bridge of any kind.

![LaserScan in native RViz2 on macOS](../../docs/img/stage3-scan-macos.png)

## Why native, and not Docker

The first working version of this stage rendered RViz2 inside a Docker container
([`tools/rviz-mac`](../rviz-mac)) and shipped the frames to the Mac over VNC. Rendering worked
(31 fps), but the container never received a single DDS packet from the robot. Measured on the
same Wi-Fi link:

| Path | Multicast delivered |
|---|---|
| Mac → Raspberry Pi | 5 / 5 |
| Raspberry Pi → Mac | 5 / 5 |
| Raspberry Pi → container (`bridge` network) | 0 / 5 |
| Raspberry Pi → container (`--net=host`) | 0 / 5 |

Docker Desktop on macOS runs Linux containers inside a lightweight VM. The container lives in
that VM's network (`192.168.65.0/24`) behind NAT; multicast is not forwarded into it, and
`--net=host` gives the VM's namespace, not the Mac's. The macOS-only "Enable host networking"
setting (`vm.network.hostNetworkingEnabled`) exists to let containers reach the host as
`localhost` — it still does not put a LAN address on the container, and the interface list is
unchanged after enabling it and restarting the engine.

DDS discovery is multicast-based by default, so no amount of port publishing fixes this cleanly.
Running RViz2 natively removes the VM from the path entirely.

## Requirements

- macOS on Apple Silicon
- ~2.5 GB of disk
- no `sudo` anywhere: everything lives in the user's home directory

## Install

```bash
curl -fL -o /tmp/micromamba \
  https://github.com/mamba-org/micromamba-releases/releases/latest/download/micromamba-osx-arm64
mkdir -p "$HOME/ros2-mac/bin" && mv /tmp/micromamba "$HOME/ros2-mac/bin/" 
chmod +x "$HOME/ros2-mac/bin/micromamba"

export MAMBA_ROOT_PREFIX="$HOME/ros2-mac"
"$MAMBA_ROOT_PREFIX/bin/micromamba" create -y -p "$MAMBA_ROOT_PREFIX/env" \
  -c https://conda.anaconda.org/robostack-humble -c conda-forge \
  ros-humble-rviz2 ros-humble-ros2cli ros-humble-tf2-tools
```

The packages are prebuilt for `osx-arm64` by [RoboStack](https://robostack.github.io/); nothing is
compiled locally. If a channel download stalls on a flaky link, the resolver can work from a local
mirror instead — download `repodata.json.zst` for both channels and the package files it lists,
then point `micromamba` at `file://` URLs of those directories.

## Run

```bash
./run-rviz.sh                 # /scan view, fixed frame base_laser
./run-rviz.sh my.rviz         # any other config
```

`run-rviz.sh` exports `ROS_DOMAIN_ID=42` (matching the robot) and `ROS_LOCALHOST_ONLY=0`, then
starts RViz2 with [`config/rviz/scan.rviz`](../../config/rviz/scan.rviz).

The same, by hand:

```bash
export ROS_DOMAIN_ID=42 ROS_LOCALHOST_ONLY=0
export MAMBA_ROOT_PREFIX="$HOME/ros2-mac"
"$MAMBA_ROOT_PREFIX/bin/micromamba" run -p "$MAMBA_ROOT_PREFIX/env" \
  rviz2 -d /path/to/darkpaw-v3-ros2/config/rviz/scan.rviz
```

## What was verified

| Check | Result |
|---|---|
| `rclpy` importable in the env | Python 3.14, ROS 2 Humble |
| Topic list on the Mac | `/scan`, `/tf_static`, `/rosout`, `/parameter_events` |
| `/scan` on the robot | 10.0 Hz, 360°, 500 rays, `frame_id: base_laser` |
| Subscriber seen from the robot side | `Subscription count: 1`, node `rviz` |
| Rendering | 31 fps, OpenGL 2.1 (GLSL 1.2), `Scan` status OK |

The OpenGL version is what macOS hands to Qt through the compatibility profile; RViz2 renders
correctly at that level, which is why this route also avoids the llvmpipe software renderer used
by the Docker image.

## Notes

- `ros-humble-ros2cli` ships only the `ros2` core: `ros2 topic`, `ros2 node` and friends are
  separate packages (`ros-humble-ros2topic`, `ros-humble-ros2node`, ...). Add them if you want
  the CLI on the Mac; it is not needed for RViz2.
- `Displays → Global Options → Fixed Frame` must name a frame that exists. With only the LiDAR
  driver running, that is `base_laser`; after SLAM is up, it becomes `map`.
