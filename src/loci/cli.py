"""The command line: the four tools of the MCP server, and serve, create and describe (BUILD-PLAN §1.5).

    loci serve PLACE [--files DIR] [--recorded] [--model M] [--producer P]   MCP over stdio; makes PLACE when it is missing
    loci create PLACE
    loci remember PLACE [FILE|-] [--files DIR] [--json]          the call as JSON (default: stdin)
    loci recall PLACE [JSON|-] [--json]                         a recall object, inline or on stdin; none: the brief
    loci view PLACE [JSON|-] [--out DIR] [--json]               a view object, inline or on stdin (default): an old look or the map; images go to DIR
    loci forget PLACE (--observation R | --id H | --claim C) --reason TEXT [--json]
    loci describe [--core | --markdown] [--recorded]            the tools and the core | the core a server serves | docs/reference.md
    loci describe --hooks [SERVER]                              the host hooks, as JSON for Claude Code's settings or Codex's hooks.json
    loci explore PLACE [--port 8765] [--no-open]                the place's mental map in the browser, read-only (people, not agents)
    loci check PLACE [--json]                                   every stored file against its hash, read-only; exit code 1 when one is damaged or missing

A command prints the reply's text (`--json`: its data); an error prints as JSON on stderr, with exit code 2. `view --out DIR` writes the
reply's images (`map.png`, or each file of the look under its base name), the bytes the MCP server sends, and says what it wrote (with
`--json` on stderr, so stdout stays the data). `--producer` (default agent) and `--model` say who writes, before or after the command.
`--recorded` is the agent's server of a loop that records the looks (a second `loci serve --producer loop` does): the lean tools and core,
and a `remember` that annotates a named look. There are no environment variables."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path, PurePosixPath
from typing import Any

from . import __version__, contract, hooks, reference
from .errors import LociError
from .memory import Memory, Reply


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="loci", description="A plug-and-play spatio-temporal memory for agents, over MCP.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--producer", default="agent", help="who writes: agent (default), person, or a tool's name")
    parser.add_argument("--model", help="the AI model that writes")
    who = argparse.ArgumentParser(add_help=False)
    who.add_argument("--producer", default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    who.add_argument("--model", default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    commands = parser.add_subparsers(dest="command", required=True)

    def command(name: str, help: str, place: bool = True, json_flag: bool = False) -> argparse.ArgumentParser:
        sub = commands.add_parser(name, help=help, parents=[who])
        if place:
            sub.add_argument("place", help="the place folder")
        if json_flag:
            sub.add_argument("--json", action="store_true", help="print the reply's data as JSON instead of its text")
        return sub

    serve = command("serve", "serve the place to an agent over MCP (stdio); makes it when missing")
    serve.add_argument("--files", metavar="DIR", help="the folder remember's file paths may read; a path outside it is refused")
    serve.add_argument("--recorded", action="store_true",
                       help="the agent's server when the loop records the looks: remember annotates a look, with the lean tools and core")
    command("create", "make a new place")
    remember = command("remember", "remember one look and what the agent judges about it, as JSON", json_flag=True)
    remember.add_argument("file", nargs="?", help="a JSON file, or - for stdin (default)")
    remember.add_argument("--files", metavar="DIR", help="the files folder: the folder the call's file paths may read")
    recall = command("recall", "ask the memory (a recall object as JSON)", json_flag=True)
    recall.add_argument("question", nargs="?", help="inline JSON or - for stdin; none asks for the brief")
    view = command("view", "look again at an old look or draw the map (a view object as JSON), writing its images to --out", json_flag=True)
    view.add_argument("question", nargs="?", help="inline JSON or - for stdin (default)")
    view.add_argument("--out", metavar="DIR", help="the folder to write the images to: map.png, or each file of the look under its name")
    forget = command("forget", "withdraw an observation, a thing or a claim", json_flag=True)
    forget.add_argument("--observation", help="r-...: everything that run said")
    forget.add_argument("--id", help="a handle or name: everything said about that thing")
    forget.add_argument("--claim", help="c-...: one claim")
    forget.add_argument("--reason", help="why (required)")
    explore = command("explore", "open the place's 3D mental map in the browser, read-only")
    explore.add_argument("--port", type=int, default=8765, help="the port on 127.0.0.1 (default 8765; 0 picks a free one)")
    explore.add_argument("--no-open", action="store_true", help="serve without opening the browser")
    command("check", "check every stored file against its hash; exit code 1 when one is damaged or missing", json_flag=True)
    describe = command("describe", "the tools and the core, or the generated reference", place=False)
    describe.add_argument("--core", action="store_true", help="print the core text a server serves")
    describe.add_argument("--markdown", action="store_true", help="print docs/reference.md (both roles)")
    describe.add_argument("--recorded", action="store_true", help="the recorded role's tools and core, for the agent's server of a loop that records")
    describe.add_argument("--hooks", nargs="?", const=contract.SERVER, metavar="SERVER",
                          help="print the host hooks as JSON, for Claude Code's settings or Codex's hooks.json (SERVER: what the host calls loci)")
    return parser


def _json(text: str, where: str) -> Any:
    try:
        return json.loads(text)
    except ValueError as error:
        raise LociError("invalid_field", f"not valid JSON: {error}", where=where, allowed=["a JSON object"]) from None


def _read(source: str | None) -> str:
    """A JSON file's text, or stdin's when `source` is None or `-`."""
    if source in (None, "-"):
        return sys.stdin.read()
    path = Path(source)
    if not path.is_file():
        raise LociError("not_found", "no such file", where=source, allowed=["a JSON file", "- for stdin"])
    return path.read_text(encoding="utf-8-sig")


def _emit(text: str) -> None:
    """Write text and a newline to stdout as UTF-8 with LF endings, so redirected output is the same on every platform."""
    sys.stdout.flush()
    sys.stdout.buffer.write((text + "\n").encode("utf-8"))
    sys.stdout.flush()


def _show(reply: Reply, as_json: bool) -> None:
    _emit(json.dumps(reply.data, indent=2, ensure_ascii=False) if as_json else reply.text)


def _write_images(reply: Reply, out: str | None, as_json: bool) -> None:
    """Write the images of a `view` reply into `out` and say what was written, or, with no `out`, that nothing was. The names are
    `map.png` for the map and, for a look, the base names of the files the reply says it showed (the images come in their order)."""
    if not reply.images:
        return
    said = (lambda line: print(line, file=sys.stderr)) if as_json else _emit
    if out is None:
        said(f"{len(reply.images)} image(s) not written: give --out DIR.")
        return
    names = ["map.png"] if reply.data.get("form") == "map" else [PurePosixPath(f["name"]).name for f in reply.data["files"] if f["shown"]]
    folder = Path(out)
    folder.mkdir(parents=True, exist_ok=True)
    for name, (_, data) in zip(names, reply.images, strict=True):
        (folder / name).write_bytes(data)
        said(f"Wrote {(folder / name).as_posix()} ({len(data)} bytes).")


def _run(args: argparse.Namespace) -> int:
    who = {"producer": args.producer, "model": args.model}
    if args.command == "describe":
        _emit(json.dumps(hooks.settings(args.hooks), indent=2) if args.hooks else
              reference.markdown() if args.markdown else contract.core(args.recorded) if args.core else reference.overview(args.recorded))
        return 0
    if args.command == "serve":
        from .server import serve
        serve(args.place, files=args.files, recorded=args.recorded, **who)
        return 0
    if args.command == "explore":
        from .explore import run
        run(args.place, port=args.port, open_browser=not args.no_open)
        return 0
    if args.command == "check":
        with Memory.open_readonly(args.place, live=True) as memory:
            reply = memory.check()
        _show(reply, args.json)
        return 1 if reply.data["damaged"] or reply.data["missing"] else 0
    if args.command == "create":
        with Memory.create(args.place, **who) as memory:
            _emit(f"Made a place at {memory.root}")
        return 0
    if args.command == "remember":
        question = _json(_read(args.file), "observation")
        with Memory.open(args.place, create=True, files=args.files, **who) as memory:
            _show(memory.remember(question), args.json)
    elif args.command == "view":
        question = _json(_read(args.question) if args.question in (None, "-") else args.question, "view")
        with Memory.open(args.place, create=False, **who) as memory:
            reply = memory.view(question)
        _show(reply, args.json)
        _write_images(reply, args.out, args.json)
    elif args.command == "recall":
        question = _json(_read(args.question) if args.question == "-" else args.question or "{}", "recall")
        with Memory.open(args.place, create=False, **who) as memory:
            _show(memory.recall(question), args.json)
    else:
        asked = {key: getattr(args, key) for key in ("observation", "id", "claim", "reason") if getattr(args, key) is not None}
        with Memory.open(args.place, create=False, **who) as memory:
            _show(memory.forget(asked), args.json)
    return 0


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        return _run(args)
    except LociError as error:
        print(json.dumps(error.as_dict(), ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
