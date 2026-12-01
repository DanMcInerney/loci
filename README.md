# Loci

Loci is a [spatial-memory experiment](#comparisons) that lets a coding agent record what it sees through a camera, recall where things were, and replay its memory in 3D.

[![Animated 13-second tour of a coding agent’s apartment map. The camera orbits the grey remote as the clock moves between its coffee-table and hall-console sightings.](docs/explorer/apartment-tour.gif)](https://mcinerney.ai/writings/i-gave-a-robot-a-memory/assets/apartment-tour.webm)

[Play the full-size video](https://mcinerney.ai/writings/i-gave-a-robot-a-memory/assets/apartment-tour.webm) · [Read the release post](https://mcinerney.ai/writings/i-gave-a-robot-a-memory/)

This is a fun way to find out what an LLM can remember from lousy pictures. For a production robot I’d use lidar, depth sensing and a voxel map. Even for answering questions, [timestamped images and a notes file are tough to beat](#comparisons).

## Install and replay the apartment

You need Git, Python 3.11+ and [uv](https://docs.astral.sh/uv/getting-started/installation/). The bundled replay runs locally without a GPU, a model account or a dataset download.

```sh
git clone https://github.com/DanMcInerney/loci.git
cd loci
uv run --no-dev python examples/apartment/replay.py places/apartment
uv run --no-dev loci explore places/apartment
```

In the explorer, search for **grey remote**, select it and rewind to **09:33:08**. It’s on the coffee table. At **09:34:29** it’s on the hall console. The sample reconstructs 60 poses and 17 remembered things from the agent’s saved observations. The original camera photos and their overlays in the video come from the full run. [Replay details](examples/apartment/README.md)

## Connect a coding agent

Use the line for your MCP host. Each starts the server from Git and creates the place on first use.

```sh
codex mcp add loci -- uvx --from "loci[mcp] @ git+https://github.com/DanMcInerney/loci" loci serve ~/.loci/home
```

```sh
claude mcp add loci -- uvx --from "loci[mcp] @ git+https://github.com/DanMcInerney/loci" loci serve ~/.loci/home
```

To question the sample, replace `~/.loci/home` with the absolute path to `places/apartment`. To let the agent attach new pictures, add `--files DIR`. If the first Git build exceeds Codex’s 10 s startup window, warm the cache with `uvx --from "loci[mcp] @ git+https://github.com/DanMcInerney/loci" loci describe` or increase `startup_timeout_sec`. For a pip install from the checkout, use `python -m pip install .` for the CLI or `python -m pip install ".[mcp]"` for the server.

## How it works

A **look** is a timestamp, the camera pose if available, and any sensor files supplied. Loci keeps the files by content hash and the observations in an append-only SQLite ledger. The agent supplies the interpretation. Either the agent records a whole look, or the robot loop records it and an agent connected with `--recorded` annotates it later.

![The robot loop records an image, time and pose. The model attaches a sighting of the grey remote. A later query derives a position from the claims in force at the requested time.](docs/figures/anatomy-of-a-look.png)

| Tool | What it does |
| --- | --- |
| `remember` | Record a look or annotate one with objects, distances, state changes and notes. |
| `recall` | Ask what was where at a given time, what changed, or what the agent knew before a correction. |
| `view` | Reopen the original sensor evidence or render a map from the current beliefs. |
| `forget` | Withdraw an incorrect observation with a reason. Its history remains available. |

Each write records who made it. Loci derives beliefs from the claims in force for the requested time. A better model can reopen an old frame and revise an estimate without making the robot do another lap. [Agent guide](docs/agents.md) · [Tool contracts](docs/reference.md) · [Storage design](DESIGN.md)

## Comparisons

**Tape** gives the agent timestamped raw images and a notes file. An agent can reopen a picture to look for something it never thought to write down.

On a **344-frame warehouse route**, Sol scored **0.720 with tape**, **0.693 with live-only Loci**, and **0.762 with both**. Luna and Astra scored higher with live-only Loci than with tape alone on that route. All three saw the same live frames and answered the same 15 questions at a 25,000-token compaction threshold. Live-only Loci had zero stored images and no file reader. The detector-only setup gave the answering agent YOLO boxes and estimated depth through Loci. Each cell is one run.

![Scores for Luna, Sol and Astra with live-only Loci, Loci plus tape, tape alone, and a YOLO/depth database. Separate panels show the six-question apartment and fifteen-question warehouse.](docs/figures/memory-setups.png)

Across **19 SpatiotemporalBench development cases**, an early Sol run averaged **0.594 with tape and 0.589 with Loci** on 73 answerable memory questions, weighting each case equally. Tape used about half the input tokens, though its early image lookup omitted the old pose header. When both systems returned the image and pose, the mean difference in favor of Loci was **0.007 for Luna** and **0.187 for Sonnet**. Both paired 95% intervals included zero.

For straight question answering, start with the pictures. Loci earns its keep when you want to inspect an object’s history, see which observation put it on the map, or let another agent correct it later. [Matched comparisons and method](https://mcinerney.ai/writings/i-gave-a-robot-a-memory/#matched-comparisons) · [Per-question results](https://mcinerney.ai/writings/i-gave-a-robot-a-memory/assets/warehouse-memory-results.json) · [Research log](FINDINGS.md) · [Run the benchmarks](benchmarks/README.md)

The camera imagery is from [SpatiotemporalBench](https://github.com/DanMcInerney/SpatiotemporalBench). [Dataset and scene credits](https://huggingface.co/datasets/DanMcInerney/spatiotemporalbench/blob/v0.11.0/CREDITS.md) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
