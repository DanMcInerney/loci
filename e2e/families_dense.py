"""A denser world, for the sensitivity run of the stage 2 admission (a wrapper of `worlds.World`; `worlds.py` is not touched).

`dense(world, factor)` is the same world with `factor` times as many objects: each thing that joins places (a door, a corridor: a thing
with `connects`) stays one, every other thing is copied `factor - 1` times under the name `<name>.<k>`, shifted a little, with the same
dynamics, schedule, states and size. The stops, the spaces and the passages are the world's own, so the same walk sees more things in
every look, and a mission's record (the notes a scribe writes, the claims loci keeps) grows with the factor while the number of looks does
not. It asks one thing of the admission: how much of a `tape` agent's answer is that its notes still read back in `notes`' window."""
from __future__ import annotations

import math
from dataclasses import replace

from worlds import Stay, World

SHIFT = 0.05                          # a clone sits this share of the world's range (`fov_m`) away from the thing it copies, per copy


def dense(world: World, factor: int) -> World:
    """`world` with `factor` times as many objects (the passages stay single)."""
    if factor <= 1:
        return world
    things = dict(world.things)
    for name, thing in world.things.items():
        if thing.connects:
            continue
        for k in range(1, factor):
            angle, reach = 2 * math.pi * k / factor + 0.5, SHIFT * world.fov_m * k
            dx, dy = reach * math.cos(angle), reach * math.sin(angle)
            schedule = tuple(Stay(s.t_from, s.t_to, s.space, None if s.position is None else (s.position[0] + dx, s.position[1] + dy, s.position[2]))
                             for s in thing.schedule)
            things[f"{name}.{k}"] = replace(thing, name=f"{name}.{k}", schedule=schedule)
    return replace(world, things=things)
