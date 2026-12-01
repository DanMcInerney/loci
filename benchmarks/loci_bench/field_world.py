"""Scenes with exact truth for the end-to-end suite: a MuJoCo world of plain, recognisable things (trees, benches, cars,
sheds, bins...) photographed by a pinhole camera that returns colour, depth along the optical axis, and which thing each
pixel shows. Things are mocap bodies, so a scene can change between photos: a car drives on, a bench is moved, a bin is
taken away. World coordinates are east-north-up metres; cameras use loci's convention (x right, y down, z forward).
The kinds, `Thing` and `wall_box` are in field_kinds.py (MuJoCo-free)."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import mujoco
import numpy as np

from .field_kinds import COLOURS, KINDS, Thing, extent, wall_box  # noqa: F401  (extent: the other simulator modules take it from here)

WIDTH, HEIGHT, FOCAL = 800, 600, 600.0
CAMERA = {"width": float(WIDTH), "height": float(HEIGHT), "fx": FOCAL, "fy": FOCAL, "cx": WIDTH / 2, "cy": HEIGHT / 2}
AWAY = (0.0, 0.0, -100.0)                          # where a thing goes when it is taken away: under the ground


@dataclass
class Moving:
    """A thing that drives in a straight line: at `start` at time 0, `velocity` metres per second."""
    thing: Thing
    start: tuple[float, float]
    velocity: tuple[float, float]

    def where(self, time: float) -> tuple[float, float]:
        return (self.start[0] + self.velocity[0] * time, self.start[1] + self.velocity[1] * time)


def look_at(position, target, up=(0.0, 0.0, 1.0)) -> np.ndarray:
    """Camera-to-world rotation (x right, y down, z forward) for a camera at `position` looking at `target`."""
    forward = np.asarray(target, float) - np.asarray(position, float)
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, np.asarray(up, float))
    right /= np.linalg.norm(right)
    return np.column_stack([right, np.cross(forward, right), forward])


@dataclass
class Shot:
    rgb: np.ndarray                             # (H, W, 3) uint8
    depth: np.ndarray                           # (H, W) float32, metres along the optical axis; 0 where there is sky
    owner: np.ndarray                           # (H, W) int: index of the thing each pixel shows, -1 for ground or sky
    position: np.ndarray
    rotation: np.ndarray                        # camera to world
    labels: list[str]                           # what each thing index is, in a detector's words
    names: list[str]                            # which thing each index is (truth, for grading)
    centres: list[np.ndarray | None] = field(default_factory=list)   # truth: each thing's centre (world), None when away
    looks: list[str] = field(default_factory=list)                   # truth: what each thing looks like (colour, kind)


class World:
    def __init__(self, things: list[Thing], ground: str = "grass", road: tuple[float, float, float] | None = None,
                 movers: list[Moving] | None = None, room: tuple[float, float, float] | dict | None = None, *,
                 size: tuple[int, int] = (WIDTH, HEIGHT), walls: list[dict] | None = None, half_size: float = 120.0):
        """`road`: a strip of tarmac running east-west, (north of its centre line, half width, half length). `room`: walls
        and a ceiling around the origin, (half width east-west, half depth north-south, height). `size`: the image's
        (width, height); the field of view stays what it is at 800 x 600. `walls`: free-standing wall pieces (`wall_box`),
        which occlude but are no thing. `half_size`: how far the ground reaches from the origin."""
        self.things = list(things) + [m.thing for m in movers or []]
        self.movers = {m.thing.name: m for m in movers or []}
        self.room, self.walls = room, list(walls or [])
        self.width, self.height = size
        focal = FOCAL * self.width / WIDTH
        self.camera = {"width": float(self.width), "height": float(self.height), "fx": focal, "fy": focal,
                       "cx": self.width / 2, "cy": self.height / 2}
        self.model = mujoco.MjModel.from_xml_string(_mjcf(self.things, ground, road, room, self.camera, self.walls, half_size))
        self.data = mujoco.MjData(self.model)
        self.renderer = mujoco.Renderer(self.model, self.height, self.width)
        self._camera = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_CAMERA, "eye")
        body_of = {mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, t.name): i for i, t in enumerate(self.things)}
        self._thing_of_geom = np.array([body_of.get(int(b), -1) for b in self.model.geom_bodyid] + [-1])

    def close(self) -> None:
        self.renderer.close()

    def where(self, thing: Thing, time: float) -> tuple[float, float] | None:
        mover = self.movers.get(thing.name)
        return mover.where(time) if mover else thing.where(time)

    def centre(self, name: str, time: float) -> np.ndarray | None:
        thing = next(t for t in self.things if t.name == name)
        where = self.where(thing, time)
        return None if where is None else np.array([where[0], where[1], KINDS[thing.kind][2]])

    def shoot(self, position, target, time: float = 0.0) -> Shot:
        for thing in self.things:
            where = self.where(thing, time)
            mocap = self.model.body_mocapid[mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, thing.name)]
            self.data.mocap_pos[mocap] = AWAY if where is None else (where[0], where[1], 0.0)
            yaw = math.radians(self.yaw(thing, time))
            self.data.mocap_quat[mocap] = (math.cos(yaw / 2), 0.0, 0.0, math.sin(yaw / 2))
        rotation = look_at(position, target)
        quat = np.zeros(4)
        mujoco.mju_mat2Quat(quat, (rotation @ np.diag([1.0, -1.0, -1.0])).flatten())   # MuJoCo cameras: y up, looking along -z
        self.model.cam_pos[self._camera], self.model.cam_quat[self._camera] = position, quat
        mujoco.mj_forward(self.model, self.data)
        self.renderer.update_scene(self.data, camera="eye")
        rgb = self.renderer.render().copy()
        self.renderer.enable_depth_rendering()
        depth = self.renderer.render().copy()
        self.renderer.disable_depth_rendering()
        self.renderer.enable_segmentation_rendering()
        segments = self.renderer.render().copy()
        self.renderer.disable_segmentation_rendering()
        geom = np.where(segments[..., 1] == int(mujoco.mjtObj.mjOBJ_GEOM), segments[..., 0], -1)
        owner = self._thing_of_geom[geom]
        depth[segments[..., 0] < 0] = 0.0                                     # sky: no reading
        return Shot(rgb, depth.astype(np.float32), owner, np.asarray(position, float), rotation, [t.label for t in self.things],
                    [t.name for t in self.things], [self.centre(t.name, time) for t in self.things],
                    [f"{t.colour or ''} {t.kind}".strip() for t in self.things])

    def yaw(self, thing: Thing, time: float) -> float:
        """Which way a thing faces at a time: a mover that turns (a car on a route, a door swinging) says so itself."""
        mover = self.movers.get(thing.name)
        return mover.yaw(time) if hasattr(mover, "yaw") else thing.yaw_deg


def _geom(kind: str, size, pos, rgba: str) -> str:
    rgba = COLOURS.get(rgba, rgba) + " 1"
    x, y, z = pos
    if kind == "wheel":
        return f'<geom type="cylinder" size="{size[0]} {size[1]}" pos="{x} {y} {z}" euler="90 0 0" rgba="{rgba}" contype="0" conaffinity="0"/>'
    if kind == "xcylinder":                       # a cylinder lying along x (a fallen log)
        return f'<geom type="cylinder" size="{size[0]} {size[1]}" pos="{x} {y} {z}" euler="0 90 0" rgba="{rgba}" contype="0" conaffinity="0"/>'
    return f'<geom type="{kind}" size="{" ".join(str(s) for s in size)}" pos="{x} {y} {z}" rgba="{rgba}" contype="0" conaffinity="0"/>'


def _walls(room) -> str:
    """Walls and a ceiling. `room` is (half width, half depth, height) for one room round the origin, or a house:
    {"pieces": [(x0, y0, x1, y1, z0, z1), ...] (axis-aligned wall pieces, split round doorways), "ceiling": (x0, y0, x1,
    y1), "height": h}."""
    if room is None:
        return ""
    if not isinstance(room, dict):
        hx, hy, height = room
        room = {"pieces": [(-hx, -hy, hx, -hy, 0, height), (-hx, hy, hx, hy, 0, height), (-hx, -hy, -hx, hy, 0, height),
                           (hx, -hy, hx, hy, 0, height)], "ceiling": (-hx, -hy, hx, hy), "height": height}
    wall, t = '<geom type="box" size="{:.4f} {:.4f} {:.4f}" pos="{:.4f} {:.4f} {:.4f}" rgba="{} 1" contype="0" conaffinity="0"/>', 0.05
    out = []
    for x0, y0, x1, y1, z0, z1 in room["pieces"]:
        colour = ".86 .84 .8" if y0 == y1 else ".82 .84 .86"
        half_x, half_y = (abs(x1 - x0) / 2 + t, t) if y0 == y1 else (t, abs(y1 - y0) / 2 + t)
        out.append(wall.format(half_x, half_y, (z1 - z0) / 2, (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, colour))
    cx0, cy0, cx1, cy1 = room["ceiling"]
    out.append(wall.format((cx1 - cx0) / 2 + t, (cy1 - cy0) / 2 + t, t, (cx0 + cx1) / 2, (cy0 + cy1) / 2, room["height"] + t, ".95 .95 .95"))
    return "".join(out)


def _pieces(walls: list[dict]) -> str:
    """Free-standing wall pieces as static boxes."""
    out = []
    for wall in walls:
        x, y, half, thick, yaw = wall_box(wall)
        height = float(wall.get("height_m", 2.5))
        out.append(f'<geom type="box" size="{half:.4f} {thick:.4f} {height / 2:.4f}" pos="{x:.4f} {y:.4f} {height / 2:.4f}" '
                   f'euler="0 0 {yaw:.4f}" rgba=".8 .78 .74 1" contype="0" conaffinity="0"/>')
    return "".join(out)


def _mjcf(things: list[Thing], ground: str, road, room=None, camera: dict = CAMERA, walls=(), half_size: float = 120.0) -> str:
    grounds = {"grass": ('rgb1=".3 .48 .22" rgb2=".34 .52 .25" mark="random" random="0.08" markrgb=".22 .38 .16"', 60),
               "paving": ('rgb1=".62 .6 .56" rgb2=".58 .56 .52" mark="edge" markrgb=".45 .44 .42"', 40),
               "wood": ('rgb1=".55 .4 .27" rgb2=".5 .36 .24" mark="edge" markrgb=".4 .28 .18"', 150)}
    grounds |= {"tarmac": ('rgb1=".3 .3 .32" rgb2=".27 .27 .29" mark="edge" markrgb=".2 .2 .22"', 40), "floor": grounds["wood"]}
    texture, repeat = grounds[ground]
    repeat = round(repeat * half_size / 120)
    bodies = []
    for thing in things:
        _, geoms, _, _ = KINDS[thing.kind]
        colour = COLOURS.get(thing.colour, thing.colour) if thing.colour else None
        inner = "\n      ".join(_geom(*g) for g in geoms(colour))
        bodies.append(f'<body name="{thing.name}" mocap="true" pos="0 0 -100">\n      {inner}\n    </body>')
    strip = ""
    if road is not None:
        north, half_width, half_length = road
        dashes = "".join(f'<geom type="box" size="1.2 0.08 0.004" pos="{x} {north} 0.012" rgba=".95 .95 .9 1" contype="0" conaffinity="0"/>'
                         for x in range(-int(half_length), int(half_length), 6))
        strip = (f'<geom type="box" size="{half_length} {half_width} 0.005" pos="0 {north} 0.005" rgba=".22 .22 .24 1" '
                 f'contype="0" conaffinity="0"/>{dashes}')
    return f"""<mujoco model="e2e scene">
  <statistic extent="50" center="0 0 0"/>
  <visual>
    <global offwidth="{int(camera["width"])}" offheight="{int(camera["height"])}"/>
    <map znear="0.002" zfar="10"/>
    <quality shadowsize="4096"/>
    <headlight ambient=".35 .35 .35" diffuse=".35 .35 .35" specular="0 0 0"/>
  </visual>
  <asset>
    <texture name="sky" type="skybox" builtin="gradient" rgb1=".55 .72 .92" rgb2=".92 .95 1" width="512" height="512"/>
    <texture name="ground" type="2d" builtin="checker" {texture} width="512" height="512"/>
    <material name="ground" texture="ground" texrepeat="{repeat} {repeat}" reflectance="0"/>
  </asset>
  <worldbody>
    <light directional="true" dir="-0.35 -0.45 -1" diffuse=".65 .65 .6" castshadow="{"false" if room else "true"}"/>
    <geom name="ground" type="plane" size="{half_size:g} {half_size:g} 0.1" material="ground" contype="0" conaffinity="0"/>
    {strip}{_walls(room)}{_pieces(walls)}
    <camera name="eye" pos="0 0 1.5" fovy="{math.degrees(2 * math.atan(camera["height"] / 2 / camera["fx"])):.6f}"/>
    {chr(10).join("    " + b for b in bodies)}
  </worldbody>
</mujoco>"""
