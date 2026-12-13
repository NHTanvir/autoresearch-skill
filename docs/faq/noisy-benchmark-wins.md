# How do I stop an agent keeping noisy benchmark wins?

Run the metric twice by hand. If the numbers differ, the loop needs noise handling, or a lucky run will be "kept".

```
ars init --metric "python bench.py" --direction min --repeats 3 --min-delta 2%
```

- `--repeats 3` runs the metric three times per step and uses the median, so one outlier does not decide.
- `--min-delta 2%` keeps a change only if the median beats the best by at least 2% of the best value. Use a plain number (`--min-delta 0.05`) for an absolute gap.

Pick a `--min-delta` a little above the spread you saw. `.ars/results.tsv` keeps every raw run in the `metric_runs` column, so you can check the spread later.
