"""The arithmetic of the map-wgs84 join (LEDGER-AND-MENTAL-MAP.md §2.1, §3.1): a local east-north-up plane about a latitude and
longitude, and the fit of the rotation and offset that carry it onto the map from the looks that hold a pose in both frames.

The plane is the same small-area approximation loci has always used (error under 0.1% within 10 km). A map direction is an
east-north direction turned anticlockwise by `rotation_deg`; a body facing `heading` east-anticlockwise in the plane faces
`heading + rotation_deg` on the map. A compass reading `c` (clockwise from north) is the east-anticlockwise heading `90 - c`.
Plain tuples; standard library only."""
from __future__ import annotations

import math
from dataclasses import dataclass

EARTH_RADIUS_M = 6_371_008.8    # mean Earth radius for the local tangent plane (error under 0.1% within 10 km)
SPREAD_K = 3.0                  # displacements fit a rotation only when the links are spread wider than this many doubts


@dataclass(frozen=True, slots=True)
class Link:
    """A look stated in both frames: its geodetic position and its map position, the map yaw and compass bearing when it gave
    both, and the doubts it stated (position in metres, yaw in degrees)."""
    lat: float
    lon: float
    alt: float | None
    x: float
    y: float
    z: float
    yaw_deg: float | None
    compass_deg: float | None
    sigma_m: float
    yaw_sigma_deg: float


@dataclass(frozen=True, slots=True)
class Fit:
    """The plane about (`lat0`, `lon0`, `alt0`) that best carries the links onto the map, with the rotation's doubt and the
    doubt of the offset (the common error of the links' positions)."""
    lat0: float
    lon0: float
    alt0: float
    rotation_deg: float
    sigma_deg: float
    offset: tuple[float, float]
    offset_sigma_m: float
    links: int


def enu(lat: float, lon: float, alt: float | None, lat0: float, lon0: float, alt0: float) -> tuple[float, float, float]:
    """East, north and up in metres of a point about the origin (up 0 when the point has no altitude)."""
    east = EARTH_RADIUS_M * math.cos(math.radians(lat0)) * math.radians(lon - lon0)
    north = EARTH_RADIUS_M * math.radians(lat - lat0)
    return east, north, 0.0 if alt is None else alt - alt0


def geodetic(east: float, north: float, up: float | None, lat0: float, lon0: float, alt0: float) -> dict[str, float]:
    """The inverse of `enu`: {lat, lon} and, when `up` is given, alt."""
    found = {"lat": lat0 + math.degrees(north / EARTH_RADIUS_M),
             "lon": lon0 + math.degrees(east / (EARTH_RADIUS_M * math.cos(math.radians(lat0))))}
    if up is not None:
        found["alt"] = up + alt0
    return found


def rotate(x: float, y: float, degrees: float) -> tuple[float, float]:
    """(x, y) turned anticlockwise by `degrees`."""
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return c * x - s * y, s * x + c * y


def difference(a: float, b: float) -> float:
    """The signed angle from `b` to `a` in degrees, within (-180, 180]."""
    return 180.0 - (180.0 - (a - b)) % 360.0


def circular_mean(angles: list[float]) -> float:
    """The mean direction of angles in degrees, within [0, 360)."""
    return math.degrees(math.atan2(sum(math.sin(math.radians(a)) for a in angles),
                                   sum(math.cos(math.radians(a)) for a in angles))) % 360.0


def fit(links: list[Link]) -> Fit | None:
    """The join from the looks that hold a pose in both frames, in world-time order; None when they do not fix a rotation. The rotation
    is within (-180, 180] degrees.

    The rotation comes from the links with a yaw and a compass bearing (circular mean of map yaw minus the east-anticlockwise
    heading; its doubt from their stated doubts and their scatter), else, from two or more links spread wider than `SPREAD_K`
    times their doubt, from their displacements (the rotation that best carries the plane's displacements onto the map's, with a
    doubt from the doubt over the spread). The offset is the mean residual. The plane's origin is the first link's position and the
    altitude of map z = 0 the mean of the links' altitudes less their z."""
    if not links:
        return None
    lat0, lon0 = links[0].lat, links[0].lon
    heights = [link.alt - link.z for link in links if link.alt is not None]
    alt0 = sum(heights) / len(heights) if heights else 0.0
    plane = [enu(link.lat, link.lon, link.alt, lat0, lon0, alt0)[:2] for link in links]
    aimed = [index for index, link in enumerate(links) if link.yaw_deg is not None and link.compass_deg is not None]
    if aimed:
        turns = [links[i].yaw_deg - (90.0 - links[i].compass_deg) for i in aimed]
        rotation = circular_mean(turns)
        spread = [links[i].yaw_sigma_deg ** 2 + difference(turn, rotation) ** 2 for i, turn in zip(aimed, turns, strict=True)]
        sigma = math.sqrt(sum(spread)) / len(aimed)
    else:
        found = _from_displacements(links, plane)
        if found is None:
            return None
        rotation, sigma = found
    rotation = difference(rotation, 0.0)
    residuals = []
    for link, (east, north) in zip(links, plane, strict=True):
        x, y = rotate(east, north, rotation)
        residuals.append((link.x - x, link.y - y))
    offset = (sum(r[0] for r in residuals) / len(links), sum(r[1] for r in residuals) / len(links))
    scatter = sum((r[0] - offset[0]) ** 2 + (r[1] - offset[1]) ** 2 for r in residuals)
    offset_sigma = math.sqrt(sum(link.sigma_m ** 2 for link in links) + scatter) / len(links)
    return Fit(lat0, lon0, alt0, rotation, sigma, offset, offset_sigma, len(links))


def _from_displacements(links: list[Link], plane: list[tuple[float, float]]) -> tuple[float, float] | None:
    """The rotation (degrees) and its doubt from the links' positions alone, or None when they are not spread wider than
    `SPREAD_K` times their doubt (a GPS fix or two inside their own noise says nothing of direction)."""
    if len(links) < 2:
        return None
    doubt = max(link.sigma_m for link in links)
    spread = max(math.dist((a.x, a.y), (b.x, b.y)) for index, a in enumerate(links) for b in links[index + 1:])
    if not spread > SPREAD_K * doubt or spread == 0.0:
        return None
    n = len(links)
    cx, cy = sum(link.x for link in links) / n, sum(link.y for link in links) / n
    ce, cn = sum(p[0] for p in plane) / n, sum(p[1] for p in plane) / n
    cross = dot = reach = 0.0
    for link, (east, north) in zip(links, plane, strict=True):
        e, nn, x, y = east - ce, north - cn, link.x - cx, link.y - cy
        cross += e * y - nn * x
        dot += e * x + nn * y
        reach += x * x + y * y
    rotation = math.degrees(math.atan2(cross, dot)) % 360.0
    residual = 0.0
    for link, (east, north) in zip(links, plane, strict=True):
        x, y = rotate(east - ce, north - cn, rotation)
        residual += (link.x - cx - x) ** 2 + (link.y - cy - y) ** 2
    noise = math.hypot(doubt, math.sqrt(residual / n))
    return rotation, math.degrees(math.atan2(noise, math.sqrt(reach)))
