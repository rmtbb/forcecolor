#!/usr/bin/env python3
"""
make_demo.py — render the forcecolor "hyperframes" demo (mp4 + gif).

Shows a fuzzy extracted PNG getting cleaned in real time: a scan line sweeps
across the hero image turning the fuzzy halo into one solid color, with a
magnified edge inset so you can actually see the fuzz vanish.

    python3 demo/make_demo.py                 # uses ../lock.png, color black
    python3 demo/make_demo.py my.png "#1d9bf0"

Outputs demo/forcecolor_demo.mp4 and demo/forcecolor_demo.gif.
Needs Pillow + numpy + ffmpeg.
"""
import os
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from forcecolor import force_color, parse_color  # noqa: E402

W, H = 1280, 720
FPS = 30
BG = (13, 13, 18)
PANEL = (22, 22, 30)
ACCENT = (29, 155, 240)
INK = (235, 236, 240)
SUB = (140, 142, 152)

F_SANS = "/System/Library/Fonts/SFNS.ttf"
F_MONO = "/System/Library/Fonts/SFNSMono.ttf"


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def checkerboard(size, sq=12, a=(40, 40, 50), b=(30, 30, 38)):
    w, h = size
    img = Image.new("RGB", size, a)
    d = ImageDraw.Draw(img)
    for y in range(0, h, sq):
        for x in range(0, w, sq):
            if (x // sq + y // sq) % 2:
                d.rectangle([x, y, x + sq, y + sq], fill=b)
    return img


def fit(img, box):
    img = img.copy()
    img.thumbnail(box, Image.LANCZOS)
    return img


def rounded_panel(draw, xy, radius=18, fill=PANEL):
    draw.rounded_rectangle(xy, radius=radius, fill=fill)


def ease(t):  # smoothstep
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def composite_on(bg_rgb, fg_rgba, pos):
    layer = Image.new("RGBA", bg_rgb.size, (0, 0, 0, 0))
    layer.paste(fg_rgba, pos, fg_rgba)
    return Image.alpha_composite(bg_rgb.convert("RGBA"), layer).convert("RGB")


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "lock.png")
    color = parse_color(sys.argv[2] if len(sys.argv) > 2 else "black")
    cmd = f'forcecolor {os.path.basename(src)} -c "{"#%02x%02x%02x" % color}"'

    original = Image.open(src).convert("RGBA")
    cleaned = force_color(Image.open(src), color, threshold=128, feather=24)

    # hero display size
    hero_box = (360, 380)
    o_disp = fit(original, hero_box)
    c_disp = fit(cleaned, hero_box)
    hw, hh = o_disp.size
    hx = (W - hw) // 2
    hy = 200
    board = checkerboard((hw, hh))

    # magnified edge inset — top-left shoulder of the artwork where fuzz lives
    bb = original.getbbox() or (0, 0, original.width, original.height)
    cx = bb[0] + int((bb[2] - bb[0]) * 0.30)
    cy = bb[1] + int((bb[3] - bb[1]) * 0.10)
    crop = 46
    region = (cx - crop // 2, cy - crop // 2, cx + crop // 2, cy + crop // 2)
    zoom = 5
    o_zoom = original.crop(region).resize((crop * zoom, crop * zoom), Image.NEAREST)
    c_zoom = cleaned.crop(region).resize((crop * zoom, crop * zoom), Image.NEAREST)
    zboard = checkerboard(o_zoom.size, sq=10)
    iw, ih = o_zoom.size
    ix = W - iw - 70
    iy = hy + 6

    f_title = font(F_SANS, 46)
    f_tag = font(F_SANS, 24)
    f_lbl = font(F_SANS, 22)
    f_small = font(F_SANS, 18)
    f_cmd = font(F_MONO, 24)

    frames_dir = os.path.join(HERE, "frames")
    if os.path.exists(frames_dir):
        shutil.rmtree(frames_dir)
    os.makedirs(frames_dir)

    HOLD_A, SWEEP, HOLD_B = 22, 60, 30
    total = HOLD_A + SWEEP + HOLD_B

    for i in range(total):
        if i < HOLD_A:
            p = 0.0
        elif i < HOLD_A + SWEEP:
            p = ease((i - HOLD_A) / SWEEP)
        else:
            p = 1.0

        frame = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(frame)

        # header
        d.text((70, 54), "forcecolor", font=f_title, fill=INK)
        d.text((70, 116), "one clean color · zero fuzzy halo",
                font=f_tag, fill=SUB)
        d.rounded_rectangle([W - 250, 64, W - 70, 110], radius=23,
                            fill=(28, 30, 40))
        d.ellipse([W - 238, 78, W - 218, 98], fill=ACCENT)
        d.text((W - 208, 76), "PNG cleaner", font=f_small, fill=INK)

        # hero panel
        rounded_panel(d, [hx - 24, hy - 24, hx + hw + 24, hy + hh + 24])
        hero = board.copy()
        # left of the sweep line shows the CLEANED art, right shows ORIGINAL
        split = int(hw * p)
        hero.paste(c_disp, (0, 0), c_disp)
        if split < hw:
            right = o_disp.crop((split, 0, hw, hh))
            hero.paste(right, (split, 0), right)
        frame.paste(hero, (hx, hy))
        # sweep line + glow
        if 0 < split < hw:
            lx = hx + split
            d.line([lx, hy, lx, hy + hh], fill=ACCENT, width=3)
            for gw, ga in ((10, 60), (20, 28)):
                glow = Image.new("RGBA", (gw * 2, hh), (0, 0, 0, 0))
                ImageDraw.Draw(glow).rectangle([0, 0, gw * 2, hh],
                                               fill=ACCENT + (ga,))
                frame.paste(Image.alpha_composite(
                    frame.convert("RGBA").crop((lx - gw, hy, lx + gw, hy + hh)),
                    glow).convert("RGB"), (lx - gw, hy))

        d.text((hx - 4, hy + hh + 36), "BEFORE → AFTER", font=f_lbl, fill=SUB)

        # magnified inset
        rounded_panel(d, [ix - 16, iy - 44, ix + iw + 16, iy + ih + 56],
                      radius=14, fill=(18, 18, 26))
        d.text((ix - 6, iy - 38), "edge, 5× zoom", font=f_small, fill=SUB)
        zsplit = int(iw * p)
        zoomed = zboard.copy()
        zoomed.paste(c_zoom, (0, 0), c_zoom)
        if zsplit < iw:
            rz = o_zoom.crop((zsplit, 0, iw, ih))
            zoomed.paste(rz, (zsplit, 0), rz)
        frame.paste(zoomed, (ix, iy))
        d.rectangle([ix, iy, ix + iw, iy + ih], outline=(60, 62, 74), width=1)
        if 0 < zsplit < iw:
            d.line([ix + zsplit, iy, ix + zsplit, iy + ih], fill=ACCENT, width=2)
        msg = "fuzzy halo" if p < 0.5 else "solid + crisp"
        d.text((ix - 6, iy + ih + 14), msg, font=f_small,
               fill=(SUB if p < 0.5 else ACCENT))

        # command bar
        cy0 = H - 96
        rounded_panel(d, [70, cy0, W - 70, cy0 + 50], radius=12, fill=(18, 18, 26))
        d.ellipse([88, cy0 + 19, 100, cy0 + 31], fill=(80, 82, 96))
        d.text((118, cy0 + 12), "$ ", font=f_cmd, fill=ACCENT)
        d.text((140, cy0 + 12), cmd, font=f_cmd, fill=INK)

        frame.save(os.path.join(frames_dir, f"f{i:04d}.png"))

    print(f"rendered {total} frames")

    mp4 = os.path.join(HERE, "forcecolor_demo.mp4")
    gif = os.path.join(HERE, "forcecolor_demo.gif")
    pattern = os.path.join(frames_dir, "f%04d.png")

    subprocess.run(["ffmpeg", "-y", "-framerate", str(FPS), "-i", pattern,
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags",
                    "+faststart", mp4], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    palette = os.path.join(frames_dir, "palette.png")
    subprocess.run(["ffmpeg", "-y", "-i", pattern, "-vf",
                    "fps=20,scale=720:-1:flags=lanczos,palettegen", palette],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(["ffmpeg", "-y", "-framerate", str(FPS), "-i", pattern,
                    "-i", palette, "-lavfi",
                    "fps=20,scale=720:-1:flags=lanczos[x];[x][1:v]paletteuse",
                    gif], check=True, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL)

    shutil.rmtree(frames_dir)
    print(f"wrote {mp4}")
    print(f"wrote {gif}")


if __name__ == "__main__":
    main()
