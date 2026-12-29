#!/usr/bin/env python3
"""Scripted motion demo for the DarkPaw MuJoCo model.

Run:
    python3 sim/darkpaw_demo.py --test     # no window: check what the trot does
    mjpython sim/darkpaw_demo.py           # viewer (macOS: the window needs mjpython)

The sequence is time-based and repeats forever:
    0-1 s   stand (X stance)
    1-4 s   squat / rise, all four legs (+-20 mm)
    4-7 s   wave the front-left leg (lift, tilt, hip)
    7 s ..  trot: diagonal pairs (FL+RR, FR+RL) alternate every half cycle

Why MuJoCo and not RViz: RViz draws whatever the robot publishes (no physics),
MuJoCo computes contacts, gravity and actuator torque limits. That is where a gait
is tested before it is allowed on the real servos.
"""
from __future__ import annotations

import argparse
import math
import sys
import time
from pathlib import Path

import mujoco
import mujoco.viewer

from darkpaw_sim import LEGS, MODEL_PATH, STAND_HIP, Robot

TROT_START = 7.0
TROT_FREQ = 1.2          # cycles per second
TROT_HIP = 0.28          # rad, swing amplitude around TROT_BASE
TROT_BASE = 0.20         # rad, stance half-angle for walking (hip range is +-0.50)
TROT_LIFT = 0.012        # m, shin retraction during the swing phase (limit +0.013)
TROT_RAMP = 2.0          # s, blend from the stand stance to the walking stance
PAIRS = (("fl", "rr"), ("fr", "rl"))


def smooth_pulse(x: float) -> float:
    """0 outside [0, 1], smooth bump to 1 in the middle."""
    if x <= 0.0 or x >= 1.0:
        return 0.0
    return 0.5 - 0.5 * math.cos(2.0 * math.pi * x)


def set_pose(t: float, robot: Robot) -> str:
    """Drive the 12 actuators for time t (seconds). Returns the phase name."""
    if t < 1.0:
        robot.stand()
        return "stand"

    if t < 4.0:
        robot.stand()
        lift = 0.020 * math.sin(2.0 * math.pi * 0.5 * (t - 1.0))
        for leg in LEGS:
            robot.set(leg, "lift", lift)
        return "squat"

    if t < 7.0:
        robot.stand()
        u = (t - 4.0) / 3.0
        robot.set("fl", "lift", TROT_LIFT * smooth_pulse(u))
        robot.set("fl", "tilt", 0.35 * smooth_pulse(u))
        robot.set("fl", "hip", -TROT_BASE + 0.20 * math.sin(2.0 * math.pi * u))
        return "wave"

    robot.stand()
    k = min(1.0, (t - TROT_START) / TROT_RAMP)
    phi = 2.0 * math.pi * TROT_FREQ * max(0.0, t - TROT_START - TROT_RAMP)
    for index, pair in enumerate(PAIRS):
        phase = phi + math.pi * index
        swing = max(0.0, math.sin(phase))
        for leg in pair:
            # front legs forward (negative hip), rear legs back: same sign as the X stance
            base = -TROT_BASE if leg in ("fl", "fr") else TROT_BASE
            trot = base + TROT_HIP * math.cos(phase)
            robot.set(leg, "hip", STAND_HIP[leg] + k * (trot - STAND_HIP[leg]))
            robot.set(leg, "lift", k * TROT_LIFT * swing)
    return "trot"


def selftest(robot: Robot, trot_seconds: float = 8.0) -> int:
    """No window: play stand -> squat -> wave -> trot and report the result."""
    model, data = robot.m, robot.d
    mujoco.mj_resetDataKeyframe(model, data, 0)
    x0 = None
    last_phase = ""
    while data.time < TROT_START + trot_seconds:
        t = float(data.time)
        last_phase = set_pose(t, robot)
        mujoco.mj_step(model, data)
        if x0 is None and t >= TROT_START:
            x0 = float(data.qpos[0])
    w, x, y, z = (float(v) for v in data.qpos[3:7])
    roll = math.degrees(math.atan2(2.0 * (w * x + y * z), 1.0 - 2.0 * (x * x + y * y)))
    pitch = math.degrees(math.asin(max(-1.0, min(1.0, 2.0 * (w * y - z * x)))))
    print(f"phases played up to {last_phase!r}; trot {trot_seconds:.0f} s: "
          f"body moved {(float(data.qpos[0]) - x0) * 1000:+.0f} mm forward, "
          f"height {data.qpos[2] * 1000:.1f} mm, roll {roll:+.1f} deg, pitch {pitch:+.1f} deg")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="DarkPaw motion demo")
    parser.add_argument("--test", action="store_true", help="no viewer, run the trot only")
    args = parser.parse_args()

    model = mujoco.MjModel.from_xml_path(str(MODEL_PATH))
    data = mujoco.MjData(model)
    robot = Robot(model, data)

    if args.test:
        return selftest(robot)

    mujoco.mj_resetDataKeyframe(model, data, 0)
    robot.stand()
    print("demo loop: stand 1 s, squat 3 s, wave 3 s, trot forever. Close the window to stop.")

    handle = mujoco.viewer.launch_passive(model, data)
    period = 1.0 / 60.0
    try:
        while handle.is_running():
            wall = time.perf_counter()
            set_pose(float(data.time), robot)
            with robot.lock:
                for _ in range(max(1, round(period / model.opt.timestep))):
                    mujoco.mj_step(model, data)
            handle.sync()
            time.sleep(max(0.0, period - (time.perf_counter() - wall)))
    finally:
        handle.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
