# MuJoCo playground

`darkpaw_sim.py` opens the model from `urdf/darkpaw_stand.xml` in the MuJoCo viewer and
gives a small terminal command line for driving the 12 actuators.

## Install and run

```bash
python3 -m pip install --user mujoco   # once
python3 sim/darkpaw_sim.py --test      # no window: stand + squat numbers
mjpython sim/darkpaw_sim.py            # viewer + terminal prompt "mujoco> "
```

On macOS the viewer window **must** be started with `mjpython`, not `python3`:
`launch_passive` raises "requires that the Python script be run under mjpython on macOS".
`mjpython` is installed next to the package; if it is not on PATH:
`export PATH="$HOME/Library/Python/3.12/bin:$PATH"` (adjust the version). `--test` works
with plain `python3` because it never opens a window.

If you only want to check the model without a window:

```bash
python3 sim/darkpaw_sim.py --test
```

Expected output (values printed by the current model):

```
stand (3 s):          body   69.6 mm
  lift   -19 mm -> body    88.6 mm, max shin tilt 0.0375 rad
  lift   -10 mm -> body    79.6 mm, max shin tilt 0.0376 rad
  lift    +0 mm -> body    69.6 mm, max shin tilt 0.0372 rad
  lift   +10 mm -> body    61.1 mm, max shin tilt 0.0369 rad
  lift   +13 mm -> body    60.5 mm, max shin tilt 0.0369 rad
```

Two things to read from this: the body settles about 6 mm below the 76 mm of the keyframe
(the slide servo has `kp=400`), and `max shin tilt` stays near 0.037 rad: the tilt servo
(`kp=2.5`) carries the moment of the 44 mm shin offset and droops by about 2 degrees.
The slide itself does not rotate the shin.

## Scripted demo (no typing)

```bash
mjpython sim/darkpaw_demo.py         # viewer: stand -> squat -> wave -> trot, loops
python3 sim/darkpaw_demo.py --test   # no window: checks the trot, prints numbers
```

Sequence: 0-1 s stand, 1-4 s squat/rise (+-20 mm on all legs, clamped to the model
range), 4-7 s wave the front-left leg, from 7 s a trot with a 2 s ramp into the walking
stance: diagonal pairs FL+RR and FR+RL alternate at 1.2 Hz, hip swing +-0.28 rad around
a stance of +-0.20 rad, swing lift 12 mm. The `--test` mode reports about +420 mm
forward in 8 s (including the 2 s ramp), body height 66 mm, roll 0 deg, pitch -1.2 deg.

The stance sign matters: front legs must stand at a negative hip angle (forward) and
rear legs at a positive one. With the sign flipped the feet point inwards, the support
polygon collapses and the robot only shuffles in place (that was the first version).

Note for the interactive viewer: the **Joint** panel shows the actual joint positions,
and the model is held there by position servos, so dragging those sliders springs back.
Drive the actuators: **Control** panel (`*_hip_motor`, `*_tilt_motor`, `*_lift_motor`) or
the terminal commands below.

## Commands

| Command | Effect |
|---|---|
| `help` | list the commands |
| `stand` | X stance: front legs forward, shins vertical, stroke 0 |
| `squat <mm>` | all four legs: `+` lowers the body, `-` raises it |
| `lift <leg> <mm>` | parallelogram stroke of one leg (`fl fr rl rr`) |
| `tilt <leg> <deg>` | tilt that shin (crank A05); `+` = outward |
| `hip <leg> <deg>` | swing the leg (body servo); `-` = forward, `+` = back |
| `show` | current targets and body height |
| `quit` | close the viewer and exit |

Angles are degrees, strokes are millimetres. Values are clamped to the actuator ranges
of the model. The same actuators are in the viewer under **Simulation → Control**: the
sliders drive `*_hip_motor`, `*_tilt_motor`, `*_lift_motor` directly, so the terminal is
optional.

## What the model is and is not

- 3 joints per leg, one per servo: `hip` (yaw), `tilt` (shin tilt), `lift` (prismatic,
  the parallelogram). 12 actuators in total.
- Corrected CAD geometry: body 86 x 99 x 45 mm, hip yaw -> knee 66 mm, knee -> shin
  axis 44 mm (110 mm horizontal reach), shin from +35 mm above the knee to -76 mm at
  the foot bottom (111 mm), neutral body height 76 mm.
- Limits from the linkage: hip +-0.50 rad, tilt -0.10..+0.55 rad, stroke -19..+13 mm.
  Servo limits: 0.35 N*m for the hinges, 5.6 N for the slide.
- LiDAR height 0.05 m above the body centre is still a **placeholder** until it is
  measured on hardware.
- The real leg is a closed 5-bar. The tree cannot hold the loop, so the shin is a slide
  along its own axis: orientation is exact, the foot path is an idealised straight line
  instead of the real arc.
