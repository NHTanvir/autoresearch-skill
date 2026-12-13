# How do I pick a metric command for autoresearch?

A good metric command:

- **Prints one number** that you want lower (`--direction min`) or higher (`--direction max`).
- **Is fast enough** to run many times. With `--repeats 3` and a budget of 20, it runs about 60 times.
- **Is stable.** Fix random seeds, warm up, and avoid running other heavy work on the machine.
- **Lives outside the scope**, so the agent cannot change how it is measured.

Examples:

| Goal | Command | Direction |
| --- | --- | --- |
| Benchmark time | `python bench.py` | min |
| Test suite time | `python -c "import time,subprocess;t=time.time();subprocess.run(['pytest','-q']);print(time.time()-t)"` | min |
| Bundle size | `npm run build --silent && wc -c < dist/app.js` | min |
| Eval score | `python eval.py --json > out.json` with `--metric-json results.score --metric-file out.json` | max |

`ars` uses the last number printed by default. Use `--metric-regex` or `--metric-json` when the output has other numbers in it. A non-zero exit code, missing number or `--timeout` is logged as `crash`.

Add a `--guard` (usually your tests) so a faster but broken change is never kept.
