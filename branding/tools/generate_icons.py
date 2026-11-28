#!/usr/bin/env python3
"""Generate SaltyFlaw adaptive, monochrome, legacy mipmap, and 512px export icons
from branding/source/icon-color-source.jpg and branding/source/icon-mono-source.jpg.
"""

from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = ROOT / "branding" / "source"
EXPORT_DIR = ROOT / "branding" / "export"
RES_DIR = ROOT / "patches" / "F-000" / "res"

BG_RGB = (17, 17, 18)  # #111112 sampled median border of icon-color-source.jpg
BG_HEX = "#111112"

# Safe-zone scaling: mark spans ~87.5% of 1024px source.
# 0.875 * 0.68 = 59.5% of 108dp adaptive canvas (safe zone is 66/108 = 61.1%).
ADAPTIVE_SCALE = 0.68
LEGACY_SCALE = 0.86
ROUND_SCALE = 0.82

ADAPTIVE_DENSITIES = {
    "mdpi": 108,
    "hdpi": 162,
    "xhdpi": 216,
    "xxhdpi": 324,
    "xxxhdpi": 432,
}

MIPMAP_DENSITIES = {
    "mdpi": 48,
    "hdpi": 72,
    "xhdpi": 96,
    "xxhdpi": 144,
    "xxxhdpi": 192,
}


def build_color_foreground(src_path: Path) -> Image.Image:
    im = Image.open(src_path).convert("RGB")
    w, h = im.size
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px_in = im.load()
    px_out = out.load()
    br, bg, bb = BG_RGB
    low_t = 14.0
    high_t = 38.0
    for y in range(h):
        for x in range(w):
            r, g, b = px_in[x, y]
            delta = max(r - br, g - bg, b - bb, 0)
            if delta <= low_t:
                alpha = 0
            elif delta >= high_t:
                alpha = 255
            else:
                alpha = int(255.0 * (delta - low_t) / (high_t - low_t))
            px_out[x, y] = (r, g, b, alpha)
    return out


def build_mono_foreground(src_path: Path) -> Image.Image:
    im = Image.open(src_path).convert("L")
    w, h = im.size
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px_in = im.load()
    px_out = out.load()
    low_l = 95.0
    high_l = 175.0
    for y in range(h):
        for x in range(w):
            l = px_in[x, y]
            if l >= high_l:
                alpha = 0
            elif l <= low_l:
                alpha = 255
            else:
                alpha = int(255.0 * (high_l - l) / (high_l - low_l))
            px_out[x, y] = (0, 0, 0, alpha)
    return out


def place_centered(fg: Image.Image, canvas_size: int, scale: float, bg_rgba=None) -> Image.Image:
    if bg_rgba is None:
        canvas = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
    else:
        canvas = Image.new("RGBA", (canvas_size, canvas_size), bg_rgba)
    target = max(1, round(canvas_size * scale))
    resized = fg.resize((target, target), Image.Resampling.LANCZOS)
    offset = (canvas_size - target) // 2
    canvas.alpha_composite(resized, (offset, offset))
    return canvas


def apply_circle_mask(img: Image.Image) -> Image.Image:
    size = img.size[0]
    mask = Image.new("L", (size * 4, size * 4), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse((0, 0, size * 4 - 1, size * 4 - 1), fill=255)
    mask = mask.resize((size, size), Image.Resampling.LANCZOS)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    return out


def apply_rounded_mask(img: Image.Image, radius_ratio: float = 0.20) -> Image.Image:
    size = img.size[0]
    hi = size * 4
    r = round(hi * radius_ratio)
    mask = Image.new("L", (hi, hi), 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle((0, 0, hi - 1, hi - 1), radius=r, fill=255)
    mask = mask.resize((size, size), Image.Resampling.LANCZOS)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    return out


def main() -> None:
    color_src = SRC_DIR / "icon-color-source.jpg"
    mono_src = SRC_DIR / "icon-mono-source.jpg"
    if not color_src.exists() or not mono_src.exists():
        raise FileNotFoundError("Missing icon sources in branding/source/")

    color_fg = build_color_foreground(color_src)
    mono_fg = build_mono_foreground(mono_src)

    for density, size in ADAPTIVE_DENSITIES.items():
        ddir = RES_DIR / f"drawable-{density}"
        ddir.mkdir(parents=True, exist_ok=True)
        place_centered(color_fg, size, ADAPTIVE_SCALE).save(ddir / "ic_launcher_foreground.png", "PNG")
        place_centered(mono_fg, size, ADAPTIVE_SCALE).save(ddir / "ic_launcher_monochrome.png", "PNG")

    bg_rgba = (*BG_RGB, 255)
    for density, size in MIPMAP_DENSITIES.items():
        mdir = RES_DIR / f"mipmap-{density}"
        mdir.mkdir(parents=True, exist_ok=True)
        sq = place_centered(color_fg, size, LEGACY_SCALE, bg_rgba=bg_rgba)
        apply_rounded_mask(sq).save(mdir / "ic_launcher.png", "PNG")
        rd = place_centered(color_fg, size, ROUND_SCALE, bg_rgba=bg_rgba)
        apply_circle_mask(rd).save(mdir / "ic_launcher_round.png", "PNG")

    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    export_512 = place_centered(color_fg, 512, 0.90, bg_rgba=bg_rgba)
    export_512.save(EXPORT_DIR / "saltyflaw-icon-512.png", "PNG")

    drawable_dir = RES_DIR / "drawable"
    drawable_dir.mkdir(parents=True, exist_ok=True)
    (drawable_dir / "ic_launcher_background.xml").write_text(
        f'<?xml version="1.0" encoding="utf-8"?>\n'
        f'<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">\n'
        f'    <solid android:color="{BG_HEX}" />\n'
        f'</shape>\n',
        encoding="utf-8",
    )

    anydpi_dir = RES_DIR / "mipmap-anydpi"
    anydpi_dir.mkdir(parents=True, exist_ok=True)
    adaptive_xml = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
        '    <background android:drawable="@drawable/ic_launcher_background" />\n'
        '    <foreground android:drawable="@drawable/ic_launcher_foreground" />\n'
        '    <monochrome android:drawable="@drawable/ic_launcher_monochrome" />\n'
        '</adaptive-icon>\n'
    )
    (anydpi_dir / "ic_launcher.xml").write_text(adaptive_xml, encoding="utf-8")
    (anydpi_dir / "ic_launcher_round.xml").write_text(adaptive_xml, encoding="utf-8")
    print("Icons generated")


if __name__ == "__main__":
    main()
