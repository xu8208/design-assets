#!/usr/bin/env python3
"""从纹样书页面切出单个纹样，纯裁切原图像素（不重绘、不缩放），保证不变形。

用法:
    python3 crop_patterns.py <输入图片> <输出目录>

原理:
    1. 红色编号牌 -> 锚点（每个牌对应一个纹样，输出命名带牌坐标）
    2. 全页黑线连通域检测 -> 纹样块（面积大）与文字块（面积小）分离
    3. 每个牌分配给最近的纹样块
    4. 原样裁切，输出 PNG + manifest.json
    实测：商周页 7 个牌 / 7 个纹样全部正确切出，图形完整无变形。
"""
import sys
import json
from pathlib import Path
from PIL import Image
import numpy as np
from scipy import ndimage


def find_badges(arr):
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    red = (r > 140) & (g < 95) & (b < 95)
    lab, n = ndimage.label(red)
    buckets = {}
    for i in range(1, n + 1):
        ys, xs = np.where(lab == i)
        if len(xs) < 200:
            continue
        if xs.max() - xs.min() > 120 or ys.max() - ys.min() > 120:
            continue
        cx, cy = int(xs.mean()), int(ys.mean())
        key = (cx // 60, cy // 60)
        buckets.setdefault(key, []).append((cx, cy))
    out = []
    for pts in buckets.values():
        out.append({'cx': int(sum(p[0] for p in pts) / len(pts)),
                    'cy': int(sum(p[1] for p in pts) / len(pts))})
    return out


def find_pattern_blocks(arr, min_area=12000):
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    red = (r > 140) & (g < 95) & (b < 95)
    dark = (r < 100) & (g < 100) & (b < 100) & ~red
    dark = ndimage.binary_dilation(dark, iterations=1)
    lab, n = ndimage.label(dark)
    objs = ndimage.find_objects(lab)
    blocks = []
    for i, sl in enumerate(objs, start=1):
        if sl is None:
            continue
        ys, xs = np.where(lab[sl] == i)
        area = len(xs)
        if area < min_area:
            continue
        x0, x1 = sl[1].start, sl[1].stop
        y0, y1 = sl[0].start, sl[0].stop
        bw, bh = x1 - x0, y1 - y0
        if bh < 60 or bw / bh > 8:
            continue
        blocks.append({'box': (int(x0), int(y0), int(x1), int(y1)),
                       'area': int(area), 'cx': int(xs.mean()), 'cy': int(ys.mean())})
    blocks.sort(key=lambda p: -p['area'])
    return blocks


def assign(badges, blocks):
    used, pairs = set(), []
    for blk in blocks:
        best, bestd = None, 1e18
        for i, bg in enumerate(badges):
            if i in used:
                continue
            d = (bg['cx'] - blk['box'][0]) ** 2 + (bg['cy'] - blk['box'][1]) ** 2
            if d < bestd:
                bestd, best = d, i
        if best is not None and bestd < 700 ** 2:
            used.add(best)
            pairs.append((badges[best], blk))
        else:
            pairs.append((None, blk))
    return pairs


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    src, outdir = Path(sys.argv[1]), Path(sys.argv[2])
    outdir.mkdir(parents=True, exist_ok=True)

    im = Image.open(src).convert('RGB')
    arr = np.array(im)
    badges = find_badges(arr)
    blocks = find_pattern_blocks(arr)
    print(f"编号牌 {len(badges)} 个，纹样块 {len(blocks)} 个")

    manifest = []
    for i, (bg, blk) in enumerate(assign(badges, blocks), start=1):
        x0, y0, x1, y1 = blk['box']
        pad = 15
        box = (max(0, x0 - pad), max(0, y0 - pad),
               min(im.width, x1 + pad), min(im.height, y1 + pad))
        crop = im.crop(box)
        name = f"pattern_{i:02d}_{bg['cx'] if bg else 'x'}_{bg['cy'] if bg else 'y'}.png"
        crop.save(outdir / name)
        manifest.append({'file': name,
                         'badge': [bg['cx'], bg['cy']] if bg else None,
                         'crop_box': [int(v) for v in box],
                         'size': list(crop.size), 'area': blk['area']})
        print(f"  {name}: {crop.size}")

    (outdir / 'manifest.json').write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
