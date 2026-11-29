# RViz2 on macOS (Apple Silicon) via Docker

> **Status: superseded for live data.** This setup renders RViz2 correctly, but a container on
> Docker Desktop for macOS cannot be a DDS participant on the LAN: the container sits behind the
> VM's NAT and receives no multicast. It is kept as the record of the rendering work. For live
> `/scan`, use [`tools/ros2-mac`](../ros2-mac), which runs RViz2 natively. Measurements and the
> reasoning: [`docs/stage3.md`](../../docs/stage3.md).


Visualization host for the DarkPaw-V3 project. The robot runs ROS 2 Humble on a Raspberry Pi;
the Mac is only the screen. Everything here is native arm64 — no emulation, no Ubuntu VM.

![RViz2 running on macOS](../../docs/img/stage3-rviz2-macos.png)

Nothing in this image is Pi-specific: it is a plain ROS 2 Humble desktop from the official
`ros:humble` arm64 base, with the desktop tools added on top.

## Why not the "obvious" recipe

Three steps of the usual macOS guide do not survive contact with Apple Silicon:

| Usual advice | What actually happens | What this setup does |
|---|---|---|
| `osrf/ros:humble-desktop` | that tag is amd64-only, so it runs under emulation | `ros:humble` (native arm64) + `apt install ros-humble-rviz2` |
| `-v /tmp/.X11-unix:/tmp/.X11-unix` | the X11 socket is a different file on host and in the VM; the mount does nothing | no X11 socket involved at all |
| RViz2 as an X11 client on XQuartz | XQuartz refuses GLX contexts from remote clients on Apple Silicon: `BadValue ... X_GLXCreateNewContext`, and RViz2 aborts with "Unable to create the rendering window" | RViz2 renders inside the container (Xvfb + llvmpipe) and the finished frames are delivered over VNC |

Plain 2D X11 clients *do* work through XQuartz over TCP (`xeyes` was verified), so the first part
of the usual recipe is not wrong — it just cannot carry an OpenGL application.

## Display path

```
rviz2  ──►  Xvfb :1 (virtual X server, GLX)  ──►  Mesa llvmpipe  ──►  x11vnc
                                                                        │  RFB, port 5900
                                                      macOS Screen Sharing ◄┘
                                                        (127.0.0.1 only)
```

The container has no GPU, so rendering is done by Mesa's software rasterizer. That is enough:
RViz2 reports `OpenGL 4.5 (GLSL 4.5)` and renders a 1600x1000 view at ~31 fps.

## Requirements

- Docker Desktop for Apple Silicon; `docker info` must report `Architecture: aarch64`.
- macOS Screen Sharing (built in). XQuartz is **not** required for this setup.

## Build

```bash
cd tools/rviz-mac
docker build -t darkpaw-rviz:humble .
```

## Run

```bash
./run.sh
```

The script publishes VNC on the Mac's loopback and drops you into a container shell. Then:

1. On the Mac: `open vnc://127.0.0.1:5900` (Screen Sharing will ask for the password, default
   `darkpaw`, override with `-e VNC_PASSWORD=...`).
2. In the container shell: `rviz2`.

The Mac directory `$HOME/darkpaw_ws` is mounted at `/workspace`, so URDF and RViz configs written
on either side are visible on both.

## Verify

```bash
# the X server and the rasterizer are alive
glxinfo -B | grep -E "OpenGL version|renderer"

# RViz2 is really drawing, not just running
import -window root /workspace/screenshot.png
identify /workspace/screenshot.png     # 1600x1000, hundreds of KB — not a blank frame
```

A blank 1600x1000 frame compresses to ~350 bytes; a rendered RViz2 window is around 100 KB.
That size difference is a quick and reliable check.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `error getting credentials ... Keychain Error (-67674)` on any pull | the Docker CLI resolves registry auth through the macOS keychain, which is unreachable here | add `"auths": {"https://index.docker.io/v1/": {}}` to `~/.docker/config.json`; anonymous pulls then skip the keychain |
| `no matching manifest for linux/arm64` | amd64-only image tag | use `ros:humble` and add packages, as this Dockerfile does |
| `Unable to create the rendering window after 100 tries` | RViz2 is trying to use OpenGL over XQuartz | do not set `DISPLAY` to the Mac's X server; use the VNC desktop |
| `rviz2: command not found` | ROS environment not sourced (non-interactive shell) | `source /opt/ros/humble/setup.bash`, or use the interactive shell that `run.sh` opens |
| Screen Sharing cannot connect | VNC not published | check `nc -vz 127.0.0.1 5900` and `docker ps` for the port mapping |

## Known limitation: DDS discovery across Docker's NAT

Docker Desktop puts the container behind NAT. Outgoing traffic reaches the Wi-Fi network, but the
Raspberry Pi cannot open a connection back into the container, and multicast discovery does not
cross that boundary. Getting `/scan` from the Pi into this RViz2 therefore needs one of:

- published UDP ports for the DDS domain plus static unicast peers (`ROS_STATIC_PEERS`), or
- host networking with the DDS ports forwarded.

The DDS ports are derived from `ROS_DOMAIN_ID`: `7400 + 250 × domain`. With the project's domain 42
that is port 17900 and above, which is why a plain publish of 7400-7500 does not help.

This is the next step, to be verified against the live robot.
