import sys
from pathlib import Path

# e2e modules import their siblings by bare name (`import worlds`, `import loci_stdio`)
sys.path.insert(0, str(Path(__file__).parent))


def pytest_configure(config):
    config.addinivalue_line("markers", "truth: pure checks of the worlds and the scripted agent: no server, no loci memory")
    config.addinivalue_line("markers", "oracle: the T3 oracle gate (slow; run by hand with LOCI_RUN_ORACLE=1)")


HEAVY_GROUPS = ("vsi", "stbench", "field-", "stb-families-")


def pytest_collection_modifyitems(items):
    """Start the long xdist groups first, so that under `--dist loadgroup` they are not the last work a worker is handed. A stable sort:
    the order inside a group (and so its module fixtures) is as collected."""
    def heavy(item) -> bool:
        marker = item.get_closest_marker("xdist_group")
        return bool(marker and str(marker.args[0]).startswith(HEAVY_GROUPS))
    items.sort(key=lambda item: not heavy(item))
