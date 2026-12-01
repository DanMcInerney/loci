"""Rebuild the apartment memory from the observations in this directory."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import loci


def replay(memory):
    handles = {}
    looks = []
    with Path(__file__).with_name("observations.jsonl").open(encoding="utf-8") as observations:
        for line in observations:
            call = json.loads(line)
            if "look" in call:
                call["look"] = looks[call["look"]]
            seen = call.get("seen", [])
            aliases = [item["id"] for item in seen]
            for item in seen:
                item["id"] = handles.get(item["id"], "new")
                if "on" in item:
                    item["on"] = handles[item["on"]]
            reply = memory.remember(call)
            handles.update(zip(aliases, reply.data["handles"], strict=True))
            if "look" not in call:
                looks.append(reply.data["look"])
    return len(looks), len(handles)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("place", type=Path, help="new place directory to create")
    place = parser.parse_args().place.expanduser()
    if place.exists() or place.is_symlink():
        parser.error(f"{place} already exists. Choose a new directory.")

    place.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=place.parent) as staging:
        draft = Path(staging) / "place"
        with loci.create(draft, producer="apartment replay") as memory:
            looks, things = replay(memory)
        draft.rename(place)
    print(f"Created {place} with {looks} looks and {things} things.")


if __name__ == "__main__":
    main()
