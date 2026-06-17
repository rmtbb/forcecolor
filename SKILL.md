---
name: forcecolor
description: Turn a PNG into one solid color with a clean transparent background, removing the fuzzy semi-transparent halo left by background removers. Use when the user wants to recolor an image to a single flat color, "make this all one color", clean up a poorly-extracted cutout, kill a fuzzy/ghost edge on a transparent PNG, create a silhouette/stamp/mask, or turn a logo/icon a specific hex. Triggers: "force this to one color", "make it all black", "remove the fuzzy edge", "clean up this cutout", "solid color silhouette".
---

# forcecolor

Repaint every visible pixel of a PNG to a single target color **and** threshold the
alpha channel so the fuzzy anti-aliased halo from a background removal disappears,
leaving a crisp single-color silhouette on a genuinely clean transparent background.

## When to use this

- The user extracted/cut out an image and there's an ugly fuzzy ring around the edge.
- They want something forced to ONE flat color (icon, logo, silhouette, stamp, mask).
- The "transparent" body isn't actually solid (semi-transparent interior pixels).
- They give a hex/color name and an image and want it recolored cleanly.

## How to run it

The tool is a single script, `forcecolor.py`, in this skill folder. Use the user's
Python (`python3`). Pillow is required; numpy is optional (faster).

```bash
python3 forcecolor.py <input.png> -c <color> [-o <output.png>]
```

`<color>` is a hex (`#1d9bf0` / `1d9bf0` / `#fff`), a CSS name (`black`, `crimson`),
or an alias (`twitter`, `discord`, `slack`, `github`, `instagram`, `ink`, `paper`).

### Common invocations

```bash
# default: clean de-fuzz to solid black, auto-named output
python3 forcecolor.py lock.png -c black

# specific color + explicit output
python3 forcecolor.py logo.png -c "#1d9bf0" -o logo_blue.png

# whole folder
python3 forcecolor.py icons/*.png -c white --outdir clean/

# razor-sharp edge (no anti-aliasing) — pixel art / stencils
python3 forcecolor.py sticker.png -c red --hard

# flatten onto a solid background instead of transparency
python3 forcecolor.py stamp.png -c black --bg white
```

### Key flags

- `-t, --threshold 0-255` — alpha cutoff that kills the fuzz (default `128`).
  **If the result eats too much of the art, lower it (e.g. `90`); if a fuzzy ring
  survives, raise it (e.g. `160`).** This is the main knob to tune.
- `--feather N` — width of the clean anti-aliased edge band (default `24`; `0` = hard).
- `--hard` — binary edge, no anti-aliasing.
- `--bg COLOR` — flatten onto a solid background (opaque output).
- `--trim` — crop empty transparent margins.
- `--keep-alpha` — recolor only, preserve the original (fuzzy) alpha.

## What to tell the user

State the output path, the color applied, and — if you tuned `-t` — why. If the
edge looks wrong after the first run, adjust the threshold and rerun rather than
asking the user to do it. Run `python3 forcecolor.py -h` for the full option list.
