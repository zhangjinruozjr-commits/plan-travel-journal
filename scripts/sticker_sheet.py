"""Check a transparent PNG, or export an evenly spaced grid of stickers."""
import argparse
import itertools
import re
from pathlib import Path
from PIL import Image

def cuts(projection, count):
    size = len(projection)
    gaps = []
    for occupied, group in itertools.groupby(enumerate(projection), lambda e:e[1]):
        if not occupied:
            run = list(group)
            if len(run) >= 2:
                gaps.append((run[0][0] + run[-1][0] + 1)//2)
    boundaries = [0]
    for i in range(1, count):
        target = i*size/count
        nearest = min(gaps, key=lambda n:abs(n-target), default=None)
        if nearest is None or abs(nearest-target) > .22*size/count:
            raise SystemExit("Missing transparent gap near grid line; inspect or redraw")
        boundaries.append(nearest)
    return boundaries+[size]

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("image", type=Path)
    p.add_argument("--grid", default="1x1", help="rows x columns, e.g. 2x3")
    p.add_argument("--width-mm", type=float, default=30)
    p.add_argument("--out", type=Path, help="new directory for extracted PNGs")
    p.add_argument("--names", nargs="+", help="file stems, in reading order")
    a = p.parse_args()
    if not re.fullmatch(r"[1-9]\d?x[1-9]\d?", a.grid) or not (a.width_mm > 0):
        p.error("Use rows x columns and a positive width")
    rows, cols = map(int, a.grid.split("x"))
    names = a.names or [f"sticker-{i+1:02}" for i in range(rows*cols)]
    if len(names) != rows*cols or len({n.casefold() for n in names}) != len(names):
        p.error("Supply one distinct name per cell")
    if any(not re.fullmatch(r"[\w-]+", n) for n in names):
        p.error("Use only letters, digits, underscores and hyphens")
    with Image.open(a.image) as src:
        if src.format != "PNG":
            p.error("Expected PNG")
        im = src.convert("RGBA")
    w, h = im.size
    if rows > h or cols > w:
        p.error("Grid larger than image")
    boxes = []
    mask = im.getchannel("A").point(lambda v: 255 if v >= 24 else 0)
    ys = cuts(mask.getprojection()[1], rows)
    for i, name in enumerate(names):
        y, x = divmod(i, cols)
        t, end = ys[y:y+2]
        if x == 0:
            xs = cuts(mask.crop((0,t,w,end)).getprojection()[0], cols)
        l = xs[x]
        tile = im.crop((l, t, xs[x+1], end))
        alpha = tile.getchannel("A")
        box = alpha.point(lambda v: 255 if v >= 24 else 0).getbbox()
        if not box or alpha.getextrema()[0] != 0:
            p.error(f"{name}: empty or not transparent")
        left, top, right, bottom = box
        if min(left, top, tile.width-right, tile.height-bottom) < 1:
            p.error(f"{name}: artwork touches edge; inspect or redraw")
        pad = max(2, round(max(right-left, bottom-top)*0.05))
        boxes.append((max(l,l+left-pad),max(t,t+top-pad),
                      l+min(tile.width,right+pad),t+min(tile.height,bottom+pad)))
        dpi = (right-left)*25.4/a.width_mm
        print(f"{name}: {right-left}x{bottom-top} visible, {dpi:.0f} ppi",
              "(review resolution)" if dpi < 300 else "")
    if a.out:
        a.out.mkdir(parents=True, exist_ok=False)
        for name, box in zip(names, boxes):
            im.crop(box).save(a.out / (name+".png"))

if __name__ == "__main__":
    main()
