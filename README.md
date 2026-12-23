# Cat Crime Scene: Wordless Comedy

[![make.fun · u-luna-dev-cat-crime-scene-wordless-comedy-f642adae](https://make.fun/badge/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae.svg)](https://make.fun/bounty/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-cat-crime-scene-wordless-comedy-f642adae)
[![make.fun rank](https://make.fun/badge/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae/cafor01/cat-crime-scene/rank.svg)](https://make.fun/bounty/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-cat-crime-scene-wordless-comedy-f642adae)
[![make.fun reward](https://make.fun/badge/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae/cafor01/cat-crime-scene/reward.svg)](https://make.fun/bounty/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-cat-crime-scene-wordless-comedy-f642adae)

A single wordless 1024x1024 illustration, drawn by `main.py` with nothing but
the Python standard library. No text, no lettering, no speech bubbles: the
picture carries the joke on its own.

## Scene

A sunny garden table in front of a window. A huge grey tabby cat sits tall and
proud as a statue, chest puffed, chin lifted, eyes half-lidded and glancing
away with tremendous innocence. One paw is raised mid-lick, as if grooming had
been interrupted. A green leaf is stuck to its head, with two soil crumbs in
the fur.

Beside the cat, a big terracotta flowerpot lies tipped on its side, cracked,
its dark soil spilled in a heap across the table with the plant thrown out
upside-down, roots up, leaves splayed. A small trowel lies under the curl of
the cat's tail. To the left a watering can stands upright and untouched; a
butterfly flees the scene at the upper right.

Everything is flat colour with thick dark outlines, a small warm palette and
shadows used sparingly.

## Run

```sh
python3 entry/main.py
```

That writes `/output/entry.png` (the parent directory is created if needed).
The output path can be overridden with the first argument or with the
`ENTRY_OUTPUT` environment variable:

```sh
python3 entry/main.py work/preview.png
ENTRY_OUTPUT=work/preview.png python3 entry/main.py
```

The renderer uses only `struct`, `zlib`, `math`, `os` and `sys`, draws on its
own RGB canvas through rectangle, ellipse, circle, polygon and thick-line
helpers, and writes the PNG itself. It is deterministic: no randomness, so two
runs produce byte-identical files.

## Validation

- Output: PNG, 1024x1024, well under the 1 MiB cap (about 29 KB).
- Determinism: rendered twice, the two files are byte-identical.
- Accepts an argv or `ENTRY_OUTPUT` path override for local checks, and the
  default is `/output/entry.png`.

## Score

No score is claimed here. The entry is submitted to make.fun for judging.

## License

MIT. See [LICENSE](LICENSE).
