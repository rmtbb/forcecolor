#!/usr/bin/env python3
"""
forcecolor — turn a messy extracted PNG into ONE clean color, fuzz-free.

You cut something out, the background goes transparent, and you're left with a
gross semi-transparent halo around the edge and a body that isn't even one solid
color. forcecolor fixes both: it repaints every visible pixel to a single color
AND thresholds the alpha channel so the fuzzy outline disappears, leaving a crisp
silhouette on a clean transparent background.

Quick start:
    python3 forcecolor.py lock.png -c black
    python3 forcecolor.py logo.png -c "#1d9bf0" -o logo_blue.png
    python3 forcecolor.py *.png -c white --outdir clean/

Run with -h for everything.

Pure-Python fallback included, but uses numpy when present (much faster).
"""

import argparse
import os
import sys

try:
    from PIL import Image, ImageColor
except ImportError:
    sys.exit("forcecolor needs Pillow.  Install it with:  pip install Pillow")

try:
    import numpy as np
    HAVE_NUMPY = True
except ImportError:
    HAVE_NUMPY = False


# A few friendly aliases on top of every CSS color name PIL already understands.
COLOR_ALIASES = {
    "twitter": "#1d9bf0",
    "twitter-blue": "#1d9bf0",
    "discord": "#5865f2",
    "slack": "#4a154b",
    "github": "#181717",
    "ig": "#e1306c",
    "instagram": "#e1306c",
    "off-black": "#0a0a0a",
    "off-white": "#fafafa",
    "ink": "#111111",
    "paper": "#f7f7f5",
}


def parse_color(value):
    """Accept hex (#rgb/#rrggbb/rrggbb), CSS names, rgb()/hsl(), and our aliases."""
    if value is None:
        return None
    v = value.strip()
    if v.lower() in COLOR_ALIASES:
        v = COLOR_ALIASES[v.lower()]
    # bare hex without the leading '#'
    low = v.lower()
    if all(c in "0123456789abcdef" for c in low) and len(low) in (3, 6):
        v = "#" + v
    try:
        rgb = ImageColor.getrgb(v)
    except ValueError as e:
        raise argparse.ArgumentTypeError(
            f"could not understand color '{value}'. Try a hex like #1d9bf0, "
            f"a name like 'black', or an alias like 'twitter'."
        ) from e
    return rgb[:3]  # drop any alpha component; we manage alpha ourselves


def _recolor_numpy(img, rgb, lo, hi, keep_alpha):
    arr = np.asarray(img, dtype=np.uint8).copy()
    alpha = arr[..., 3].astype(np.float32)

    if keep_alpha:
        new_alpha = alpha
    elif hi <= lo:  # hard binary edge
        new_alpha = np.where(alpha >= hi, 255.0, 0.0)
    else:           # clean, tight anti-aliased edge via a levels remap
        new_alpha = np.clip((alpha - lo) / (hi - lo), 0.0, 1.0) * 255.0

    out_a = np.rint(new_alpha).astype(np.uint8)
    visible = out_a > 0
    arr[..., 0] = np.where(visible, rgb[0], 0)
    arr[..., 1] = np.where(visible, rgb[1], 0)
    arr[..., 2] = np.where(visible, rgb[2], 0)
    arr[..., 3] = out_a
    return Image.fromarray(arr, "RGBA")


def _recolor_pure(img, rgb, lo, hi, keep_alpha):
    out = Image.new("RGBA", img.size)
    src = img.load()
    dst = out.load()
    span = (hi - lo) if hi > lo else 0
    for y in range(img.height):
        for x in range(img.width):
            a = src[x, y][3]
            if keep_alpha:
                na = a
            elif span == 0:
                na = 255 if a >= hi else 0
            else:
                t = (a - lo) / span
                na = 0 if t <= 0 else 255 if t >= 1 else round(t * 255)
            dst[x, y] = (rgb[0], rgb[1], rgb[2], na) if na > 0 else (0, 0, 0, 0)
    return out


def force_color(img, rgb, threshold=128, feather=24, hard=False,
                keep_alpha=False, bg=None, trim=False):
    """Core transform. Returns a new RGBA (or RGB if bg given) Image."""
    img = img.convert("RGBA")
    if hard:
        lo = hi = threshold
    else:
        f = max(0, feather)
        lo, hi = threshold - f, threshold + f

    if HAVE_NUMPY:
        out = _recolor_numpy(img, rgb, lo, hi, keep_alpha)
    else:
        out = _recolor_pure(img, rgb, lo, hi, keep_alpha)

    if trim:
        box = out.getbbox()
        if box:
            out = out.crop(box)

    if bg is not None:
        flat = Image.new("RGBA", out.size, bg + (255,))
        flat.alpha_composite(out)
        out = flat.convert("RGB")
    return out


def derive_output(path, suffix, outdir):
    base = os.path.basename(path)
    stem, _ = os.path.splitext(base)
    name = f"{stem}{suffix}.png"
    return os.path.join(outdir, name) if outdir else os.path.join(
        os.path.dirname(path), name)


def build_parser():
    p = argparse.ArgumentParser(
        prog="forcecolor",
        description="Turn a messy extracted PNG into one clean color, fuzz-free.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""examples:
  forcecolor lock.png -c black
  forcecolor logo.png -c "#1d9bf0" -o logo_blue.png
  forcecolor icons/*.png -c white --outdir clean/
  forcecolor sticker.png -c red --hard            # razor-sharp edge, no AA
  forcecolor stamp.png -c black --bg white         # flatten onto white
  forcecolor noisy.png -c black -t 90              # lower cutoff = keep more
""")
    p.add_argument("inputs", nargs="+", help="input PNG(s); globs welcome")
    p.add_argument("-c", "--color", required=True, type=parse_color,
                   help="target color: hex (#1d9bf0), name (black), or alias (twitter)")
    g = p.add_mutually_exclusive_group()
    g.add_argument("-o", "--output", help="output path (single input only)")
    g.add_argument("--outdir", help="write results into this directory")
    p.add_argument("-t", "--threshold", type=int, default=128, metavar="0-255",
                   help="alpha cutoff that kills the fuzz (default 128; "
                        "lower keeps more of the faint edge)")
    p.add_argument("--feather", type=int, default=24, metavar="N",
                   help="width of the clean anti-aliased edge band (default 24; "
                        "0 = hard)")
    p.add_argument("--hard", action="store_true",
                   help="razor-sharp binary edge (no anti-aliasing)")
    p.add_argument("--keep-alpha", action="store_true",
                   help="legacy: recolor only, keep the original (fuzzy) alpha")
    p.add_argument("--bg", type=parse_color, default=None, metavar="COLOR",
                   help="flatten onto this background color (opaque output)")
    p.add_argument("--trim", action="store_true",
                   help="crop away empty transparent margins")
    p.add_argument("--suffix", default=None,
                   help="suffix for auto-named outputs (default: _<color>)")
    p.add_argument("-q", "--quiet", action="store_true", help="less chatter")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)

    # expand globs that the shell didn't (e.g. Windows, or quoted patterns)
    import glob
    inputs = []
    for pat in args.inputs:
        hits = glob.glob(pat)
        inputs.extend(hits if hits else [pat])
    inputs = [p for p in inputs if p.lower().endswith((".png", ".webp", ".gif",
                                                       ".tif", ".tiff"))] or inputs

    if args.output and len(inputs) > 1:
        sys.exit("--output works with a single input; use --outdir for batches.")
    if args.outdir:
        os.makedirs(args.outdir, exist_ok=True)

    hexname = "#%02x%02x%02x" % args.color
    suffix = args.suffix if args.suffix is not None else "_" + hexname.lstrip("#")

    ok = 0
    for path in inputs:
        if not os.path.isfile(path):
            print(f"  skip  {path}  (not found)", file=sys.stderr)
            continue
        try:
            img = Image.open(path)
            out = force_color(
                img, args.color,
                threshold=args.threshold, feather=args.feather, hard=args.hard,
                keep_alpha=args.keep_alpha, bg=args.bg, trim=args.trim)
            dest = args.output or derive_output(path, suffix, args.outdir)
            out.save(dest)
            ok += 1
            if not args.quiet:
                print(f"  ✓  {path}  →  {dest}   [{hexname}]")
        except Exception as e:  # noqa: BLE001 — surface, keep going
            print(f"  ✗  {path}  ({e})", file=sys.stderr)

    if not args.quiet:
        print(f"\ndone: {ok}/{len(inputs)} image(s) forced to {hexname}")
    return 0 if ok else 1


# ---- backwards compatibility with the original positional CLI --------------
def _legacy_shim(argv):
    """Old form: forcecolor.py <src> [<out>] <hex>  (no flags). Detect & adapt."""
    if "-c" in argv or "--color" in argv or "-h" in argv or "--help" in argv:
        return None
    plain = [a for a in argv if not a.startswith("-")]
    if len(plain) == 2:
        src, color = plain
        return [src, "-c", color, "-o", "modified_" + os.path.basename(src)]
    if len(plain) == 3:
        src, out, color = plain
        return [src, "-c", color, "-o", out]
    return None


if __name__ == "__main__":
    shimmed = _legacy_shim(sys.argv[1:])
    sys.exit(main(shimmed if shimmed is not None else None))
