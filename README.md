# loci

At 09:33, the grey remote was on the coffee table. A minute later it was on the hall console, in front of a stack of books. Somewhere in between, the robot had picked it up. Could a language model tell you where to look for it tomorrow, after the conversation was gone?

If I needed a robot to find its way around my house, I’d give it lidar, a depth camera and a voxel map. The chair deserves better than an LLM estimating its distance by vibes. **loci** is the experiment I wanted to run anyway. How much of a changing world can a vision-capable LLM remember if all it gets is a sequence of low-quality images and a spatiotemporal database? What changes if you also give it the camera pose?

![The 3D explorer at the end of the apartment run. A blue camera track passes a bookcase, coffee table and chair on its way to the remote by the hall console.](docs/explorer/apartment-map.png)

*One SpatiotemporalBench apartment, 60 camera frames, 98 seconds, 17 things remembered. This run gave GPT-6.1-Sol RGB images, timestamps and camera poses. The blue wireframes mark camera views. The colored shapes show what the model thought was there, with a shell for its uncertainty.* [Try this map locally](#walk-through-the-apartment).

## Where did I leave the remote?

On the first sighting, the model put the remote 1.15 metres ahead and 0.43 metres to the right, on the coffee table. It left the height blank. Thirty-eight seconds later it recorded that the remote had been picked up. By 09:34:29 it had a new position, a height and a description precise enough for a person to use. All four position estimates belonged to the same remote.

![The remote selected in the 3D explorer. The inspector shows the pick-up, the ride to the hall, and the new position on the console, alongside four timestamped sightings.](docs/explorer/apartment-remote.png)

That history is what lives in loci. A **look** keeps the original sensor files, the time, and whatever pose the camera reported. The model decides what matters and uses `remember` to write a claim about it. The files sit beside an append-only SQLite ledger. When you ask `recall` where something was, loci combines the estimates that were in force at the time you asked about. A later correction has its own timestamp. You can ask both “Where was the remote at 09:33?” and “What did you believe about it before the correction?”

Sometimes the best answer is another look. Here’s the model’s map seen through camera 37, with the original image behind it. The chair’s box grazes the seat. The person’s box lands down by their legs. Both guesses look much more convincing from across the room.

![Frame 37 with the model’s purple chair box and green person box projected over the saved camera image.](docs/explorer/i8-real-sol-run-view-from-look-overlay.jpg)

*Camera frame from Dan McInerney’s SpatiotemporalBench, shown with the loci explorer’s overlay. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [Dataset and scene credits](https://huggingface.co/datasets/DanMcInerney/spatiotemporalbench/blob/main/CREDITS.md).*

`view` gives the agent the original frame so it can change its mind. `forget` withdraws a bad observation while keeping a record of who made it. A better model can revisit the same evidence next year without making the robot do another lap.

## Walk through the apartment

You’ll need Git, Python 3.11+ and uv. If you already have the source, start in the checkout with the third line. [Install uv](https://docs.astral.sh/uv/getting-started/installation/).

```sh
git clone https://github.com/DanMcInerney/loci.git
cd loci
uv run --no-dev python examples/apartment/replay.py places/apartment
uv run --no-dev loci explore places/apartment
```

Search for **grey remote**, select it, and drag the time slider back to the first sighting. The sample replays the model’s observations and poses. You can follow the entire track and inspect all 17 things, including the remote’s four position estimates. The original photos, their camera cones and the coverage layer appear only in the full run. The replay needs no GPU, model account or dataset download.

## Give an agent a memory

From a source checkout, install the CLI in a virtual environment with `python -m pip install .`, or install the MCP server too with `python -m pip install ".[mcp]"`. For a Model Context Protocol host, the following commands register a server directly from Git. Run the line for your host, with credentials that can clone the repository.

```sh
claude mcp add loci -- uvx --from "loci[mcp] @ git+https://github.com/DanMcInerney/loci" loci serve ~/.loci/home
codex mcp add loci -- uvx --from "loci[mcp] @ git+https://github.com/DanMcInerney/loci" loci serve ~/.loci/home
```

The server creates its place on first use. To reuse the apartment, point `serve` at the full path to `places/apartment`. Add `--files DIR` to let the agent attach frames from a folder. A robot can also record its own frames while the agent annotates only the interesting ones. The four tools work from Python, the CLI and MCP. [Agent guide](docs/agents.md) · [Tool reference](docs/reference.md).

The first Git build can exceed Codex’s default 10 s startup window. Run `uvx --from "loci[mcp] @ git+https://github.com/DanMcInerney/loci" loci describe` once to warm the cache, or raise `startup_timeout_sec` for the server.

## Was the database worth it?

The toughest competitor turned out to be a folder of pictures and a notes file. In an early test on 19 SpatiotemporalBench development cases, the agent’s conversation was repeatedly shortened. On 38 questions whose evidence had fallen out of the reference agent’s context, the scores averaged by case were **0.459** with no external memory, **0.654** with loci, and **0.736** with the folder and notes. That version of loci also used twice as many input tokens as the folder. The paired interval for the score difference between them included zero. [Experiment design and results](LEDGER-AND-MENTAL-MAP.md#7-stages-arms-and-the-decisive-experiment) · [Run log](FINDINGS.md).

It was worth keeping the pictures. Even the simpler agent could open an old frame and see something it had never thought to write down. The open question is when a structured memory earns its cost. You can inspect the records, try a different write policy, or give the very same apartment to a better model. [Benchmarks](benchmarks/README.md) · [Test suite](TESTING.md) · [How the store works](DESIGN.md).
