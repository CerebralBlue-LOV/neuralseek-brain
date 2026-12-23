#!/usr/bin/env python3
"""
NeuralSeek brand: crop real product UI (mAIstro nodes, canvases, tables) out of a source PDF, always the same way.

  python crop_ui.py source.pdf 6 --list                      # numbered boxes found on page 6, plus a preview PNG
  python crop_ui.py source.pdf 6 --box 1 --out img/p06-1.png # one node, edge to edge, no background
  python crop_ui.py source.pdf 5 --area 70,300,1000,960 --out img/p05.png   # a canvas: rough area, trimmed to its content

Areas are in pixels of a 1920 px wide page. Output is rendered at 3x. Finds light boxes on dark pages (mAIstro nodes); on light pages use --area.
"""
import argparse, pathlib, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw


def page(pdf, n, width):
    d = tempfile.mkdtemp()
    subprocess.run(["pdftoppm", "-f", str(n), "-l", str(n), "-png", "-singlefile", "-scale-to-x", str(width), "-scale-to-y", "-1", pdf, d + "/p"], check=True)
    return Image.open(d + "/p.png").convert("RGB")


def boxes(im):
    from scipy import ndimage
    g = np.asarray(im.convert("L"))
    lab, _ = ndimage.label(ndimage.binary_closing(g > 150, np.ones((3, 3))))
    out = []
    for sl in ndimage.find_objects(lab):
        y, x = sl
        w, h = x.stop - x.start, y.stop - y.start
        if w > 120 and h > 24 and w * h > 5000 and (g[sl] > 150).mean() > .6: out.append((x.start, y.start, x.stop, y.stop))
    out.sort(key=lambda b: (round(b[1] / 20), b[0]))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf"); ap.add_argument("page", type=int)
    ap.add_argument("--list", action="store_true"); ap.add_argument("--box", type=int); ap.add_argument("--area"); ap.add_argument("--out")
    a = ap.parse_args()
    small = page(a.pdf, a.page, 1920)
    if a.list:
        bs = boxes(small); d = ImageDraw.Draw(small)
        for i, b in enumerate(bs, 1):
            print(f"{i}: {b[0]},{b[1]},{b[2]},{b[3]}  {(b[2]-b[0])/(b[3]-b[1]):.1f}:1"); d.rectangle(b, outline=(255, 0, 90), width=3); d.text((b[0] + 4, b[1] - 14), str(i), fill=(255, 0, 90))
        out = a.out or f"boxes-p{a.page}.png"; small.save(out); print("preview:", out); return
    if not a.out: sys.exit("--out is required")
    big, S = page(a.pdf, a.page, 5760), 3
    if a.box:
        bs = boxes(small)
        if not 1 <= a.box <= len(bs): sys.exit(f"page {a.page} has {len(bs)} boxes")
        x0, y0, x1, y1 = [v * S for v in bs[a.box - 1]]
        im = big.crop((x0 + 2, y0 + 2, x1 - 2, y1 - 2))
    elif a.area:
        x0, y0, x1, y1 = [int(float(v) * S) for v in a.area.split(",")]
        im = big.crop((x0, y0, x1, y1)); g = np.asarray(im).astype(int)
        # trim to the content: everything that differs from the local background, plus a 24 px margin
        diff = np.abs(g - np.median(np.concatenate([g[:6].reshape(-1, 3), g[-6:].reshape(-1, 3)]), axis=0)).max(axis=2) > 48
        ys, xs = np.where(diff.any(1))[0], np.where(diff.any(0))[0]
        if len(ys) and (xs[0] < 3 or ys[0] < 3 or xs[-1] > im.width - 4 or ys[-1] > im.height - 4): print("WARN: the content touches the edge of the area, it may be cut. Use a larger --area.")
        if len(ys): m = 24 * S // 2; im = im.crop((max(xs[0] - m, 0), max(ys[0] - m, 0), min(xs[-1] + m, im.width), min(ys[-1] + m, im.height)))
    else: sys.exit("use --list, --box N or --area x0,y0,x1,y1")
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True); im.save(a.out)
    print(f"{a.out}: {im.width}x{im.height} ({im.width/im.height:.2f}:1)")


if __name__ == "__main__":
    main()
