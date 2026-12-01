# A grey remote crosses the apartment

Replay the observations GPT-6.1-sol wrote while a simulated household robot carried a grey remote from a coffee table to a hall console. The source poses and times come from Dan McInerney’s SpatiotemporalBench case `0adaf8feb10a192b`. [Benchmark](https://github.com/DanMcInerney/SpatiotemporalBench) · [Dataset license (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/).

Run both commands from the repository root to create a new place and open its map.

```sh
uv run --no-dev python examples/apartment/replay.py places/apartment
uv run --no-dev loci explore places/apartment
```

To run offline with Python 3.11 or later, set `PYTHONPATH` to `src` (`export PYTHONPATH=src` in a POSIX shell or `$env:PYTHONPATH = 'src'` in PowerShell). The following commands use the checkout directly.

```sh
python examples/apartment/replay.py places/apartment
python -m loci.cli explore places/apartment
```

Search for **grey remote** in the explorer. At 09:33:08.100 UTC the agent first saw it on the coffee table. At 09:33:47.600 it recorded the robot carrying it. At 09:34:29.200 it saw the remote on the console at **(5.07, 5.94, 0.80) m** in the map frame.

The replay contains 60 looks, 17 things and five later annotations on earlier looks. Each line of [observations.jsonl](observations.jsonl) becomes one `remember` call in the original order. Object aliases and zero-based look numbers connect later observations to the handles returned during replay. World times come from the run. Each replay generates fresh record times and IDs.

The sample includes poses, camera settings, estimates, relations, states, free-space reports and notes. The original camera files, their frusta and the coverage derived from them are available only in the full recording. Two notes omit remarks about file delivery and a benchmark question.
