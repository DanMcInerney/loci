"""Stage 1b's free gate: an MCP stub that serves a draft of the agent's tools and core for one variant (B, B-nopose, C), built from loci's
real contract (the same `wire` view a server sends), so a one-line Codex call can measure the variant's fixed footprint in real tokens.

    python gate_server.py VARIANT          (stdio MCP; VARIANT in B, Bnopose, B2, C, recorded)
    python gate_server.py VARIANT --print  (the tool list and core as JSON, with their character counts)

History of the texts. B, Bnopose, B2 and C are the gate's drafts (19 October 2026), kept as they were so the gate's measurement can be
reproduced: B2 won it (1,247 tokens over `none`). Stage 1b then built B2's tools and core into loci itself: `contract.TOOLS_RECORDED` and
`contract.core(recorded=True)`, the agent's server of `loci serve --recorded`, whose texts may since have been shortened. The variant
`recorded` serves what is built, straight from `contract`, so the footprint of the shipped role is measured (the probe's `recorded`), not
that of this file's copy of B2, which no longer owns anything."""
import copy
import json
import sys

from loci import contract

RECORDED = ("files", "sensor", "time", "setup", "mounts")

REMEMBER_B = """\
Write what you judge worth remembering about one look, all or nothing. Every sensor dump your robot records is kept already, with its time and the robot's pose. look (required): the look it is about: its frame label (k12), file name or r- id.
seen: id "new" with kind, or a handle loci gave; name, description, attributes, state, confidence (0-1); at: ahead_m,left_m (left +),up_m of the robot | x,y,z,frame | lat,lon,alt, with sigma_m; size_m: {r} | {w,d,h}, with sigma_m; yaw_deg (where its w side points, anticlockwise), yaw_sigma_deg; dynamics: fixed (walls), movable (default), mobile (people), transient (spills); in, on, connects, blocks. free: level corridors you judge clear (ahead_m, width_m, bearing_deg left +). not_seen: where you looked and found nothing: {id} | {in, kinds?} | {near, radius_m, kinds?}. same, different: handle pairs. note. region: the space you are in.%s
A name that is not a handle makes a new thing; point at remembered things by handle. The reply gives new handles and changes. detail=true adds JSON.
Example: {"look":"k12","seen":[{"id":"new","kind":"sock","at":{"ahead_m":0.8,"left_m":-0.2,"sigma_m":0.1}}]}"""
POSE_LINE = """
pose: only to correct the look's pose (metres, degrees): x, y, z, yaw_deg (anticlockwise), pitch_deg (up +), roll_deg, sigma_m, yaw_sigma_deg, pitch_sigma_deg, roll_sigma_deg; or lat, lon, alt, compass_deg; or from (a look) with ahead_m, left_m, up_m, turn_deg; or "same"."""

REMEMBER_C = """\
Write what you judge worth remembering about one look, all or nothing. Every sensor dump your robot records is kept already, with its time and the robot's pose. look (required): the look it is about: its frame label (k12), file name or r- id.
seen: id "new" with kind, or a handle loci gave; name, description, state, in, on. not_seen: what you looked for here and did not find: {id} | {in, kinds?}. same, different: handle pairs. note: what matters. region: the space you are in.
A name that is not a handle makes a new thing; point at remembered things by handle. The reply gives new handles. detail=true adds JSON.
Example: {"look":"k12","seen":[{"id":"new","kind":"sock","description":"blue, under the sofa"}]}"""

RECALL_C = """\
Ask your memory. The first of these present is the form: id, brief=true, self=true, looks={near (a thing), since, until} (the looks that annotated it, or in a time window), changes_since (events after a time), what (words of a kind, name or note), in; in and what also narrow others. as_of: a world time; known_at: a past recorded_at. limit: 1-50, default 10. detail=true adds JSON."""

CORE_B = """\
loci is your long-term memory of what your robot senses: every sensor dump your robot records is kept, with its time and the robot's pose, with what you judge worth remembering about each. Your context may be summarized or cut; loci keeps what you give it. When a look shows something new or changed worth remembering for your task or later, call remember about that look. When your context begins with a summary, or before you answer about anything out of view, call recall or view first.

remember: name the look (its frame label), then new things (kind, where they are ahead, left and up of the robot with sigma_m, size) and things that moved or changed, by the handle loci gave. Unchanged things need nothing: the frames keep them. free says which way is clear; not_seen what you looked for and did not find; note what matters.

recall: where things are and were (as_of), how far apart two things are (distance), which looks covered a place (looks); brief=true re-orients you. A place is clear only if you said free; covered by a look with nothing recorded, occlusion is unknown; else unknown. view shows an old look's frames: for detail or precision, view it, then remember about it. You judge identity (same, different); forget withdraws what you got wrong."""

CORE_C = """\
loci is your long-term memory of what your robot senses: every sensor dump your robot records is kept, with its time and the robot's pose, with what you judge worth remembering about each. Your context may be summarized or cut; loci keeps what you give it. When a look shows something new or changed worth remembering for your task or later, call remember about that look. When your context begins with a summary, or before you answer about anything out of view, call recall or view first.

remember: name the look (its frame label), then new things by kind and name, what changed, by the handle loci gave, what you looked for and did not find (not_seen), and a note of what matters. Unchanged things need nothing: the frames keep them.

recall: what you remembered and which looks it rests on (looks), what changed (changes_since); brief=true re-orients you. view shows an old look's frames: for detail or precision, view it, then remember about it. You judge identity (same, different); forget withdraws what you got wrong."""

REMEMBER_B2 = """What you judge worth remembering about one look (its time, frames and the robot's pose are kept already), all or nothing. look (required): its frame label (k12), file name or r- id.
seen: id "new" with kind, or a handle loci gave; name, description, attributes, state, confidence 0-1; at: ahead_m, left_m (left +), up_m | x,y,z,frame | lat,lon,alt, with sigma_m (1-sigma m); size_m {r}|{w,d,h} with sigma_m; yaw_deg (its w side, anticlockwise), yaw_sigma_deg; dynamics: fixed, movable (default), mobile, transient; in, on, connects, blocks. free: corridors you judge clear (ahead_m, width_m, bearing_deg left +). not_seen: looked, not found: {id} | {in, kinds?} | {near (as at), radius_m, kinds?}. same, different: handle pairs. note. region. A new name makes a thing; point at known things by handle."""
RECALL_B2 = """Ask your memory; the first present is the form: id, brief=true, route={from,to}, self=true, distance=[a,b], looks={near (thing or point), radius_m, since, until}, changes_since, stale ("2h"), coverage=true, near={x,y,z,frame}|{lat,lon,alt}|{id} (radius_m, default 5), what (words), in; in, near, what narrow others. as_of: world time; known_at: a past recorded_at. limit 1-50, default 10."""
VIEW_B2 = """An earlier look's frames as stored (at most 2 images, each under 5 MiB) and a legend: its time, pose, annotations and believed things in its cones. look: frame label, file name or r- id; files: which. Then remember about it to judge it again."""
CORE_B2 = """loci is your long-term memory of what your robot senses: every sensor dump it records is kept with its time and pose, with what you judge worth remembering. Your context may be summarized or cut; loci keeps what you give it. When a look shows something new or changed worth remembering, call remember about that look. When your context begins with a summary, or before you answer about anything out of view, call recall or view first.

remember: the look's label, then new things (kind, where ahead/left/up of the robot with sigma_m, size) and what moved or changed, by handle; unchanged things need nothing. free: which way is clear; not_seen: what you looked for and did not find; note: what matters.

recall: where things are and were (as_of), distance, which looks covered a place (looks); brief=true re-orients you. Clear only where you said free; covered with nothing recorded: occlusion unknown; else unknown. view an old look for detail or precision, then remember about it. You judge identity (same, different); forget withdraws what you got wrong."""


def variant(name: str) -> tuple[list[dict], str]:
    if name == "recorded":                                           # the role as built, not a draft of it
        return contract.tools(recorded=True), contract.core(recorded=True)
    tools = copy.deepcopy(contract.TOOLS)
    remember = tools["remember"]["input_schema"]
    for key in RECORDED:
        remember["properties"].pop(key, None)
    remember["required"] = ["look"]
    if name in ("B", "Bnopose"):
        if name == "Bnopose":
            remember["properties"].pop("pose", None)
        tools["remember"]["description"] = REMEMBER_B % ("" if name == "Bnopose" else POSE_LINE)
        core = CORE_B
    elif name == "B2":
        remember["properties"].pop("pose", None)
        absent = remember["properties"]["not_seen"]["items"]["properties"]
        absent["near"] = {"type": "object"}
        tools["remember"]["description"], tools["recall"]["description"], tools["view"]["description"] = REMEMBER_B2, RECALL_B2, VIEW_B2
        core = CORE_B2
    elif name == "C":
        for key in ("pose", "free"):
            remember["properties"].pop(key, None)
        seen = remember["properties"]["seen"]["items"]["properties"]
        for key in list(seen):
            if key not in ("id", "kind", "name", "description", "state", "in", "on"):
                seen.pop(key)
        absent = remember["properties"]["not_seen"]["items"]["properties"]
        for key in ("near", "radius_m"):
            absent.pop(key, None)
        recall = tools["recall"]["input_schema"]["properties"]
        for key in ("route", "distance", "stale", "coverage", "near", "radius_m"):
            recall.pop(key, None)
        recall["looks"]["properties"].pop("radius_m", None)
        recall["looks"]["properties"]["near"] = {"type": "string"}
        tools["remember"]["description"], tools["recall"]["description"] = REMEMBER_C, RECALL_C
        core = CORE_C
    else:
        raise SystemExit(f"no variant {name}")
    listed = [{"name": n, "description": t["description"], "input_schema": contract.wire(t["input_schema"]), "meta": dict(contract.META)}
              for n, t in tools.items()]
    return listed, core


def main() -> None:
    name = sys.argv[1]
    tools, core = variant(name)
    if "--print" in sys.argv:
        entries = sum(len(json.dumps({"name": t["name"], "description": t["description"], "inputSchema": t["input_schema"], "_meta": t["meta"]},
                                     separators=(",", ":"), ensure_ascii=False)) for t in tools)
        print(json.dumps({"variant": name, "tool_characters": entries, "core_characters": len(core), "total": entries + len(core)}))
        return
    import anyio
    from mcp import types
    from mcp.server import Server
    from mcp.server.stdio import stdio_server

    async def list_tools(ctx, params):
        return types.ListToolsResult(tools=[types.Tool(name=t["name"], description=t["description"], input_schema=t["input_schema"], meta=t["meta"])
                                            for t in tools])

    async def call_tool(ctx, params):
        return types.CallToolResult(content=[types.TextContent(text="ok")])

    server = Server("loci", version="gate", instructions=core, on_list_tools=list_tools, on_call_tool=call_tool)

    async def run():
        async with stdio_server() as (read, write):
            await server.run(read, write, server.create_initialization_options())
    anyio.run(run)


if __name__ == "__main__":
    main()
