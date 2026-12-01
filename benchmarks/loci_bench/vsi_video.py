"""The one video decoder adapter (PyAV, the optional dependency group `vsi`: `uv sync --group vsi`): a VSI-Bench video's frame count, rate and
the frames at chosen indices, for vsi_package's video source. Nothing else in loci_bench decodes a video.

    info(path)                      -> VideoInfo(frames, fps, width, height): `frames` counts what the decoder yields
    keyframe_indices(frames, n)     -> np.linspace(0, frames - 1, n, dtype=int): the official adapters' rule
    frames_at(path, indices)        -> [PIL RGB image] in the order of INDICES (the video decoded once, front to back)

The frame count is decoded, not read from the container: VSI videos' headers disagree with their streams by a few frames."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image

from .errors import BenchError


@dataclass(frozen=True)
class VideoInfo:
    frames: int
    fps: float
    width: int
    height: int


def _open(path: str | Path):
    try:
        import av
    except ImportError:
        raise BenchError("missing_dependency", "PyAV is not installed", where="vsi_video",
                        allowed=["uv sync --group vsi"]) from None
    if not Path(path).is_file():
        raise BenchError("video_missing", f"no video at {path}", where=str(path), allowed=["the dataset's <dataset>/<scene>.mp4"])
    container = av.open(str(path))
    container.streams.video[0].thread_type = "AUTO"        # FFmpeg's frame threads: the same frames in the same order, several times faster
    return container


def info(path: str | Path) -> VideoInfo:
    with _open(path) as container:
        stream = container.streams.video[0]
        count = sum(1 for _ in container.decode(stream))
        return VideoInfo(count, float(stream.average_rate or 0), stream.width, stream.height)


def keyframe_indices(frames: int, n: int) -> list[int]:
    """N frame indices spread over FRAMES decoded frames: np.linspace(0, frames - 1, n, dtype=int) (may repeat when n > frames)."""
    if frames < 1 or n < 1:
        raise BenchError("invalid_config", "a video needs frames and a keyframe count", where="keyframes", allowed=["frames >= 1, n >= 1"])
    return [int(i) for i in np.linspace(0, frames - 1, n, dtype=int)]


def frames_at(path: str | Path, indices: list[int]) -> list[Image.Image]:
    """The decoded frames at INDICES as RGB images, in that order (a repeated index repeats the image)."""
    wanted = set(indices)
    found: dict[int, Image.Image] = {}
    last = max(indices, default=-1)
    with _open(path) as container:
        for i, frame in enumerate(container.decode(container.streams.video[0])):
            if i in wanted:
                found[i] = frame.to_image().convert("RGB")
            if i >= last:
                break
    missing = [i for i in indices if i not in found]
    if missing:
        raise BenchError("video_short", f"{Path(path).name} has no frame {missing[0]}", where=str(path), allowed=[f"indices below {i + 1}"])
    return [found[i] for i in indices]
