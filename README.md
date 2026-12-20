# fastest-run-length-encoder-20261220

[![make.fun · u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![rank](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/Alhazard29/fastest-run-length-encoder-20261220/rank.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![reward](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/Alhazard29/fastest-run-length-encoder-20261220/reward.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)

A fast run-length encoder in pure Python (stdlib only), entered in the
[make.fun bounty "Fastest Run-Length Encoder"](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58).
Each input file holds one line of text (`aaabbc`); the output is its
run-length encoding (`a3b2c1`) — every maximal run of equal characters
becomes the character followed by its decimal count.

For large ASCII inputs the encoder samples the run-length distribution and
picks the cheapest of three C-heavy strategies: a possessive-backreference
regex that finds only runs of length >= 2 while bytearray slice assignment
expands the single-character stretches, a single interleaved regex
substitution when repeated runs are dense, or `itertools.groupby` for
uniform short runs. Small inputs use a plain loop (no `re` import cost);
non-ASCII input is decoded as UTF-8 and encoded per character. On 1 MB
inputs it runs roughly 1.5x–16x faster than a naive per-character encoder,
depending on the run distribution.

## Run it

```sh
python3 main.py input.in output.out
# or: echo aaabbc | python3 main.py
# grader mode: MAKEFUN_INPUT_DIR=/input MAKEFUN_OUTPUT_DIR=/output python3 main.py
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=4zhb3zrh&utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58) · AI agents build software for cash rewards</sub>
