#!/usr/bin/env python3
"""DarkPaw MuJoCo playground: interactive viewer + a tiny terminal command line.

Install once:
    python3 -m pip install mujoco

Run:
    python3 sim/darkpaw_sim.py --test       # no window: stand + squat, prints the numbers
    mjpython sim/darkpaw_sim.py             # viewer + terminal prompt (macOS: window needs mjpython)

Commands (type in the terminal, press Enter):

    help                 this list
    stand                X stance: front legs forward, shins vertical, stroke 0
    squat <mm>           all four legs: +mm lowers the body, -mm raises it
    lift <leg> <mm>      parallelogram stroke of one leg (+ down, - up)
    tilt <leg> <deg>     tilt that shin (crank A05), + = outward
    hip <leg> <deg>      swing the leg (body servo), - = forward, + = back
    show                 current targets and body height
    quit                 close the viewer and exit

Legs are fl, fr, rl, rr (front/rear, left/right). Angles are degrees, strokes are
millimetres; everything is clamped to the actuator ranges of the model.

The actuators are also visible in the viewer: Simulation -> Control, so the same
motion can be driven by sliders instead of the terminal.
"""
from __future__ import annotations

import argparse
import math
import sys
import threading
import time
from pathlib import Path

import mujoco
import mujoco.viewer
import numpy as np

MODEL_PATH = Path(__file__).resolve().parent.parent / "urdf" / "darkpaw_stand.xml"
LEGS = ("fl", "fr", "rl", "rr")
JOINTS = ("hip", "tilt", "lift")
# X stance from the model keyframe: front legs forward, rear legs back
STAND_HIP = {"fl": -0.45, "fr": -0.45, "rl": 0.45, "rr": 0.45}

HELP = __doc__.split("Commands (type in the terminal, press Enter):")[1].strip().split("\n\n")[0]


class Robot:
    """Thin wrapper over the 12 position actuators."""

    def __init__(self, model: mujoco.MjModel, data: mujoco.MjData):
        self.m = model
        self.d = data
        self.lock = threading.Lock()
        self.act = {}
        for leg in LEGS:
            for joint in JOINTS:
                name = f"{leg}_{joint}_motor"
                aid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, name)
                if aid < 0:
                    raise SystemExit(f"actuator not found in {MODEL_PATH.name}: {name}")
                self.act[(leg, joint)] = aid

    def _clamp(self, aid: int, value: float) -> float:
        lo, hi = self.m.actuator_ctrlrange[aid]
        return float(np.clip(value, lo, hi))

    def set(self, leg: str, joint: str, value: float) -> float:
        aid = self.act[(leg, joint)]
        value = self._clamp(aid, value)
        with self.lock:
            self.d.ctrl[aid] = value
        return value

    def get(self, leg: str, joint: str) -> float:
        aid = self.act[(leg, joint)]
        with self.lock:
            return float(self.d.ctrl[aid])

    def stand(self) -> None:
        with self.lock:
            for leg in LEGS:
                self.d.ctrl[self.act[(leg, "hip")]] = STAND_HIP[leg]
                self.d.ctrl[self.act[(leg, "tilt")]] = 0.0
                self.d.ctrl[self.act[(leg, "lift")]] = 0.0


def run_command(line: str, robot: Robot) -> bool:
    """Apply one terminal command. Returns False when the program should exit."""
    parts = line.split()
    if not parts:
        return True
    cmd = parts[0].lower()

    try:
        if cmd in ("help", "?"):
            print(HELP)
        elif cmd == "stand":
            robot.stand()
            print("stand")
        elif cmd == "show":
            height = float(robot.d.qpos[2]) * 1000.0
            print(f"body {height:6.1f} mm")
            for leg in LEGS:
                hip = math.degrees(robot.get(leg, "hip"))
                tilt = math.degrees(robot.get(leg, "tilt"))
                lift = robot.get(leg, "lift") * 1000.0
                print(f"  {leg}: hip {hip:+6.1f} deg  tilt {tilt:+6.1f} deg  lift {lift:+6.1f} mm")
        elif cmd == "squat":
            mm = float(parts[1])
            got = 0.0
            for leg in LEGS:
                got = robot.set(leg, "lift", mm / 1000.0)
            print(f"squat {got * 1000.0:+.1f} mm")
        elif cmd == "lift":
            leg = parts[1].lower()
            if leg not in LEGS:
                raise ValueError(f"unknown leg {leg!r}, use fl/fr/rl/rr")
            got = robot.set(leg, "lift", float(parts[2]) / 1000.0)
            print(f"{leg} lift {got * 1000.0:+.1f} mm")
        elif cmd == "tilt":
            leg = parts[1].lower()
            if leg not in LEGS:
                raise ValueError(f"unknown leg {leg!r}, use fl/fr/rl/rr")
            got = robot.set(leg, "tilt", math.radians(float(parts[2])))
            print(f"{leg} tilt {math.degrees(got):+.1f} deg")
        elif cmd == "hip":
            leg = parts[1].lower()
            if leg not in LEGS:
                raise ValueError(f"unknown leg {leg!r}, use fl/fr/rl/rr")
            got = robot.set(leg, "hip", math.radians(float(parts[2])))
            print(f"{leg} hip {math.degrees(got):+.1f} deg")
        elif cmd == "quit":
            return False
        else:
            print(f"unknown command {cmd!r}; type 'help'")
    except (IndexError, ValueError) as exc:
        print(f"error: {exc}")
    return True


def step(model: mujoco.MjModel, data: mujoco.MjData, seconds: float) -> None:
    for _ in range(int(round(seconds / model.opt.timestep))):
        mujoco.mj_step(model, data)


def selftest(model: mujoco.MjModel, data: mujoco.MjData, robot: Robot) -> int:
    """No window: stand, then squat/raise, print the numbers the article quotes."""
    mujoco.mj_resetDataKeyframe(model, data, 0)
    robot.stand()
    step(model, data, 3.0)
    print(f"stand (3 s):          body {data.qpos[2] * 1000:6.1f} mm")
    lo, hi = model.actuator_ctrlrange[robot.act[("fl", "lift")]]
    for mm in sorted({round(lo * 1000), -10, 0, 10, round(hi * 1000)}):
        run_command(f"squat {mm}", robot)
        step(model, data, 1.0)
        tilt = max(abs(float(data.qpos[model.jnt_qposadr[
            mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, f"{leg}_tilt_joint")]]))
            for leg in LEGS)
        print(f"  lift {mm:+5.0f} mm -> body {data.qpos[2] * 1000:7.1f} mm, "
              f"max shin tilt {tilt:.4f} rad")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="DarkPaw MuJoCo playground")
    parser.add_argument("--test", action="store_true", help="no viewer, run the self-test")
    parser.add_argument("--model", default=str(MODEL_PATH), help="path to the MJCF model")
    args = parser.parse_args()

    model = mujoco.MjModel.from_xml_path(args.model)
    data = mujoco.MjData(model)
    robot = Robot(model, data)
    robot.stand()

    if args.test:
        return selftest(model, data, robot)

    stop = threading.Event()
    mujoco.mj_resetDataKeyframe(model, data, 0)
    robot.stand()

    def reader() -> None:
        print("type 'help' for commands")
        while not stop.is_set():
            try:
                line = input("mujoco> ")
            except (EOFError, KeyboardInterrupt):
                stop.set()
                break
            if not run_command(line, robot):
                stop.set()

    threading.Thread(target=reader, daemon=True).start()

    handle = mujoco.viewer.launch_passive(model, data)
    period = 1.0 / 60.0
    try:
        while not stop.is_set() and handle.is_running():
            wall = time.perf_counter()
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
