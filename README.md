<div align="center">

# 🎨 forcecolor

### Turn a messy extracted PNG into **one clean color** — fuzz-free.

*You cut something out, the background went transparent, and now there's a gross fuzzy halo around the edge and a body that isn't even one solid color. `forcecolor` fixes both in one shot.*

<img src="demo/forcecolor_demo.gif" width="760" alt="forcecolor demo — a fuzzy lock icon being cleaned into one solid color in real time"/>

[![Python](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Single file](https://img.shields.io/badge/single%20file-no%20build-orange.svg)](forcecolor.py)
[![Agent ready](https://img.shields.io/badge/agent-skill%20included-7c3aed.svg)](SKILL.md)

</div>

---

## The problem

Background removers (Photoshop, remove.bg, "select subject", magic-wand exports) almost always leave you with two ugly artifacts:

1. **A fuzzy halo.** The edge is a ring of *semi-transparent* pixels — a soft anti-aliased ghost of the old background. It looks fine on the color you cut it from and terrible on anything else.
2. **A body that isn't solid.** Even the "filled" interior is often 88–99% opaque, full of subtle variation, so you can never actually get one true flat color.

If your goal is a **single solid color on a clean transparent background** — a silhouette, an icon, a stamp, a sticker, a mask — that halo is the enemy.

## What forcecolor does

| | Before (`remove.bg` export) | After (`forcecolor`) |
|---|---|---|
| **edge** | wide fuzzy semi-transparent halo | crisp, tight anti-aliased edge |
| **body** | 88–99% opaque, varies | 100% solid, one color |
| **color** | whatever it was | exactly the hex you asked for |
| **bg** | "transparent" but ringed | genuinely clean transparent |

On the lock above, the fuzzy ring went from **24,208 semi-transparent pixels → 77** — and the body became fully solid. (30 KB → 2 KB, too.)

It does it by **thresholding the alpha channel**: pixels above the cutoff become fully opaque in your target color, pixels below vanish, and a narrow band in between is remapped into a clean edge instead of a wide blurry one.

---

## Install

```bash
git clone https://github.com/rmtbb/forcecolor.git
cd forcecolor
pip install -r requirements.txt   # Pillow (required) + numpy (optional, faster)
```

That's it. One file, no build step. `numpy` just makes big batches faster — it falls back to pure Pillow if you skip it.

## Use it yourself

```bash
# the everyday case — recolor + de-fuzz to solid black
python3 forcecolor.py lock.png -c black

# any color: hex, CSS name, or a brand alias
python3 forcecolor.py logo.png -c "#1d9bf0" -o logo_blue.png
python3 forcecolor.py logo.png -c twitter            # alias → #1d9bf0

# whole folder → clean output dir
python3 forcecolor.py icons/*.png -c white --outdir clean/

# razor-sharp edge with zero anti-aliasing (great for pixel/stencil work)
python3 forcecolor.py sticker.png -c red --hard

# flatten onto a solid background instead of transparency
python3 forcecolor.py stamp.png -c black --bg white
```

### Options

| Flag | What it does | Default |
|---|---|---|
| `-c, --color` | target color — hex `#1d9bf0`, name `black`, alias `twitter` | **required** |
| `-o, --output` | output path (single input) | `<name>_<hex>.png` |
| `--outdir DIR` | write a batch into this folder | — |
| `-t, --threshold` | alpha cutoff that kills the fuzz; **lower = keep more faint edge** | `128` |
| `--feather N` | width of the clean anti-aliased edge band; `0` = hard | `24` |
| `--hard` | razor-sharp binary edge, no anti-aliasing | off |
| `--bg COLOR` | flatten onto a solid background (opaque output) | transparent |
| `--trim` | crop away empty transparent margins | off |
| `--keep-alpha` | legacy: recolor only, keep the original fuzzy alpha | off |

**Tuning in one sentence:** if the cleaned edge eats too much of your art, lower `-t` (try `90`); if a fuzzy ring survives, raise it (try `160`).

### Color shortcuts

Hex (`#1d9bf0`, `1d9bf0`, `#fff`), every CSS name Pillow knows (`black`, `crimson`, `rebeccapurple`), and a few brand aliases baked in: `twitter`, `discord`, `slack`, `github`, `instagram`, `ink`, `paper`, `off-black`, `off-white`.

---

## Use it from your AI agent (Claude Code, etc.)

`forcecolor` ships with a ready-made **agent skill** so your assistant can reach for it automatically whenever you ask it to "make this image one solid color" or "clean up this cutout."

**Claude Code — install as a skill:**

```bash
# personal (all your projects):
mkdir -p ~/.claude/skills/forcecolor
cp SKILL.md forcecolor.py ~/.claude/skills/forcecolor/

# or project-scoped:
mkdir -p .claude/skills/forcecolor
cp SKILL.md forcecolor.py .claude/skills/forcecolor/
```

Then just talk to your agent:

> "There's a fuzzy edge on `badge.png` — force it to solid `#1d9bf0` and keep the transparency clean."

It'll find the skill, run `forcecolor.py`, and hand you the cleaned file. See [`SKILL.md`](SKILL.md) for the full description and trigger phrases.

> Works the same way for any agent that supports a skills/tools folder — the skill is just Markdown front-matter pointing at a single script.

---

## How it works (30 seconds)

```
original alpha:   0 ░░░░ 16 ▒▒ 128 ▓▓ 224 ██ 254   ← fuzzy gradient
                  └ halo ┘     └ edge ┘  └─ body ─┘

forcecolor remaps alpha through a levels curve centered on the threshold:
    a < (t − feather)  →   0    (halo erased → clean transparency)
    a > (t + feather)  →  255   (body forced fully solid)
    in between         →  tight clean anti-aliased edge

…and paints every surviving pixel your exact target color.
```

`--hard` collapses that band to a single binary step. `--keep-alpha` skips the remap entirely (the old recolor-only behavior).

## Regenerate the demo for your own image

The hyperframes video is reproducible — point it at anything:

```bash
python3 demo/make_demo.py my_cutout.png "#1d9bf0"
# → demo/forcecolor_demo.mp4  +  demo/forcecolor_demo.gif
```

Needs `ffmpeg` on your `PATH`.

---

## Examples

See [`examples/`](examples/) — the same lock forced to black, Twitter blue, hard red, and white-on-dark, all from the one fuzzy original.

## License

MIT © Bryan Brodsky. Go make things one color.
