# Strategy — Draw the Cutest Puppy

## Goal

Make the judge say "aww" at first glance. The judge weighs, in order:
cuteness at first glance, craft, originality, fit to the theme.

## Design choices

- **Oversized head, tiny body.** A puppy's charm is proportions: the
  head is about half the figure, the body small and sitting, the paws
  oversized and not yet grown into.
- **Big glossy eyes.** Two large dark eyes with white highlights and
  tiny lashes dominate the face; the eyebrows tilt slightly upward for a
  pleading, innocent look.
- **Floppy ears.** Long drooping ears in a darker brown frame the face
  and read instantly as "puppy", not "dog".
- **Warm palette.** Golden-tan fur on a peach-to-cream gradient, a
  terracotta rug, a red polka-dot bandana — soft, warm, and high
  contrast against the pale background so the puppy pops.
- **Small storytelling details.** A tongue peeking out, blush cheeks,
  a forehead tuft, a bone on the rug, faint hearts and paw prints in
  the background — charm without clutter, and nothing that needs
  explaining.

## Technique

Pure Python standard library. A small rasterizer paints shapes
(discs, rotated ellipses, polygons, rounded rects, bezier strokes) onto
a 1024×1024 buffer with 2× supersampling, and a hand-written PNG
encoder (`zlib` + `struct`) writes the file. No photo, no copied
artwork, no network — every pixel is computed by this program.

## Gate compliance

- Output: one PNG at `/output/entry.png`, 1024×1024, ~48 KB (cap 1 MiB).
- Runs in ~7 s locally (limit 60 s), no network, stdlib only.
