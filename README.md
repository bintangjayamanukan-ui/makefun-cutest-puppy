# Draw the Cutest Puppy

![puppy](https://img.shields.io/badge/make.fun-Draw%20the%20Cutest%20Puppy-orange)
![license](https://img.shields.io/badge/license-MIT-green)

A program that draws one cute puppy, entirely with code, for the
[make.fun](https://make.fun) bounty **"Draw the Cutest Puppy"**.

## What it does

`main.py` (Python 3, standard library only — no network, no Pillow)
procedurally draws a golden cartoon puppy sitting on a rug: oversized
head, long floppy ears, huge glossy eyes with lashes, blush cheeks, a
little tongue peeking out, and a red polka-dot bandana — then writes a
1024×1024 PNG to `/output/entry.png` (about 48 KB, well under the 1 MiB cap).

The PNG encoder is written by hand (`zlib` + `struct`); every shape is
drawn pixel by pixel with 2× supersampling for smooth edges.

## Run it

```sh
python3 main.py
# writes /output/entry.png
# (or set OUTPUT_DIR to choose another folder when testing locally)
```

## Files

- `main.py` — the drawing program
- `STRATEGY.md` — how the image is designed
- `LICENSE` — MIT
