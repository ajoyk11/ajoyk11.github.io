"""
generate_thumbs.py

Makes small web copies of the gallery photos so the Gallery page loads fast.

    files/gallery/<name>.<ext>          original (used for the full-screen view)
    files/gallery/thumbs/<name>.jpg     small copy (shown on the page, ~100-300 KB)

The thumbnail is always saved with a lowercase ".jpg" extension, whatever the
original's extension was (.JPG, .jpeg, .png ...). gallery/index.html works out
the thumbnail path on its own, so you never type it in GALLERY_ENTRIES.

Usage (from the repo root), after adding new photos to files/gallery/:
    python generate_thumbs.py            # only new / changed photos
    python generate_thumbs.py --force    # rebuild every thumbnail

Requires Pillow:  python -m pip install --user pillow
"""

import sys
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent
SRC_DIR = ROOT / "files" / "gallery"
OUT_DIR = SRC_DIR / "thumbs"

MAX_SIDE = 1000          # px, longest side (sharp on retina at 320 px wide)
TARGET_BYTES = 300_000   # aim to stay under ~300 KB
QUALITIES = (82, 75, 68, 60)
EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}


def make_thumb(src: Path, dst: Path) -> int:
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im)  # respect phone-camera rotation
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg = Image.new("RGB", im.size, (255, 255, 255))
            bg.paste(im, mask=im.split()[-1])
            im = bg
        else:
            im = im.convert("RGB")
        im.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
        for q in QUALITIES:
            im.save(dst, "JPEG", quality=q, optimize=True, progressive=True)
            if dst.stat().st_size <= TARGET_BYTES:
                break
    return dst.stat().st_size


def main() -> None:
    force = "--force" in sys.argv
    OUT_DIR.mkdir(exist_ok=True)
    made = skipped = 0
    for src in sorted(SRC_DIR.iterdir()):
        if not src.is_file() or src.suffix.lower() not in EXTS:
            continue
        dst = OUT_DIR / (src.stem + ".jpg")
        if not force and dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime:
            skipped += 1
            continue
        size = make_thumb(src, dst)
        made += 1
        print(f"{src.name:40s} {src.stat().st_size/1e6:6.2f} MB -> {size/1e3:6.0f} KB")
    print(f"\nDone: {made} thumbnail(s) made, {skipped} already up to date.")


if __name__ == "__main__":
    main()
