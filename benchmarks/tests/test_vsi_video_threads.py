"""vsi_video decodes with FFmpeg's frame threads; they must not change what is decoded. A floor package built from a real VSI-Bench video
with the threads on is byte for byte the one built without them. Skipped when PyAV or the local VSI-Bench is missing, like the e2e vsi tests."""
from __future__ import annotations

import pytest

pytest.importorskip("av")

from loci_bench import vsi_bench, vsi_data, vsi_package, vsi_subset, vsi_video

pytestmark = pytest.mark.skipif(not vsi_data.available(), reason=f"no VSI-Bench dataset at {vsi_data.root()} (set LOCI_VSI_DATA)")


def test_a_floor_package_decoded_with_frame_threads_is_byte_identical_to_one_decoded_without(tmp_path, monkeypatch):
    import av
    task = next(t for t in vsi_bench.choose(vsi_subset.load(), "vsi-smoke") if t["rung"] == "floor" and t["dataset"] == "scannet")
    rows = {r["id"]: r for r in vsi_data.questions()}
    path = vsi_data.video({"dataset": task["dataset"], "scene_name": task["scene"]})
    with vsi_video._open(path) as container:
        assert container.streams.video[0].thread_type.name == "AUTO"          # the threads are on, or this test compares a decoder with itself
    threaded_info = vsi_video.info(path)
    threaded = vsi_package.build_task(task, rows, tmp_path / "threaded")
    with monkeypatch.context() as plain:                                # the reference: the decoder as PyAV opens it, no frame threads
        plain.setattr(vsi_video, "_open", lambda p: av.open(str(p)))
        with vsi_video._open(path) as container:
            assert container.streams.video[0].thread_type.name != "AUTO"
        assert vsi_video.info(path) == threaded_info                    # the same number of decoded frames, rate and size
        reference = vsi_package.build_task(task, rows, tmp_path / "plain")
    files = sorted(p.relative_to(reference) for p in reference.rglob("*") if p.is_file())
    assert len(files) > vsi_package.KEYFRAMES
    assert files == sorted(p.relative_to(threaded) for p in threaded.rglob("*") if p.is_file())
    assert [f for f in files if (reference / f).read_bytes() != (threaded / f).read_bytes()] == []
