#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
为「上下双标题区 × 中部人像破框」封面准备两张素材：

1. band_bg.png      1242 × 530 的无缝视频画面带：
                    完整视频帧 contain 居中，边缘羽化进同帧放大铺满的背景，
                    不使用抠图、美颜或改脸。
2. person_cutout.png 从完整帧里用 macOS Vision 前景实例遮罩取出的人像透明图，
                    保留原始像素（只做遮罩与 0.5px 边缘柔化），不加白边、不改脸。

用法：
  python3 popout_assets.py --frame "/path/frame.png" --outdir "/path/outdir"
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SWIFT_MASK = os.path.join(HERE, 'subject_mask.swift')
BAND_W, BAND_H = 1242, 530
BAND_FEATHER = 78


def _frame_key(frame_path):
    st = os.stat(frame_path)
    raw = f'{os.path.abspath(frame_path)}|{st.st_size}|{st.st_mtime_ns}'
    return hashlib.sha1(raw.encode('utf-8')).hexdigest()[:16]


def build_band(frame_rgb, out_path, width=BAND_W, height=BAND_H, feather=BAND_FEATHER):
    """完整帧 contain 居中 + 同帧 coverscale 背景，两者用羽化遮罩衔接。"""
    fw, fh = frame_rgb.size
    # 背景：同帧放大铺满，裁掉溢出部分
    sc = max(width / fw, height / fh)
    cw, ch = max(width, round(fw * sc)), max(height, round(fh * sc))
    cover = frame_rgb.resize((cw, ch), Image.LANCZOS)
    left, top = (cw - width) // 2, (ch - height) // 2
    cover = cover.crop((left, top, left + width, top + height))
    bg = np.asarray(cover).astype(np.float32)

    # 完整帧：contain 居中
    sc2 = min(width / fw, height / fh)
    nw, nh = max(1, round(fw * sc2)), max(1, round(fh * sc2))
    contained = frame_rgb.resize((nw, nh), Image.LANCZOS)
    x0, y0 = (width - nw) // 2, (height - nh) // 2
    canvas = np.zeros((height, width, 3), dtype=np.float32)
    canvas[y0:y0 + nh, x0:x0 + nw, :] = np.asarray(contained).astype(np.float32)

    fh_edge = min(feather, max(1, nw // 2))
    fv_edge = min(feather, max(1, nh // 2))
    xs = np.arange(width, dtype=np.float32)
    ys = np.arange(height, dtype=np.float32)
    ah = np.zeros(width, dtype=np.float32)
    inside_x = (xs >= x0) & (xs < x0 + nw)
    ah[inside_x] = np.minimum(np.minimum((xs[inside_x] - x0) / fh_edge,
                                         (x0 + nw - xs[inside_x]) / fh_edge), 1.0)
    av = np.zeros(height, dtype=np.float32)
    inside_y = (ys >= y0) & (ys < y0 + nh)
    av[inside_y] = np.minimum(np.minimum((ys[inside_y] - y0) / fv_edge,
                                         (y0 + nh - ys[inside_y]) / fv_edge), 1.0)
    alpha = np.clip(av[:, None] * ah[None, :], 0.0, 1.0)[..., None]
    out = bg * (1 - alpha) + canvas * alpha
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGB').save(out_path, optimize=True)


def generate_mask(frame_path, mask_path):
    swift = shutil.which('swift')
    if not swift:
        raise RuntimeError('找不到 swift（macOS 系统自带）——无法自动抠像')
    p = subprocess.run([swift, SWIFT_MASK, frame_path, mask_path],
                       capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError('Vision 前景遮罩失败：' + (p.stderr or p.stdout).strip())


def build_cutout(frame_rgb, mask_path, out_path, feather=0.5):
    mask = Image.open(mask_path).convert('L')
    if mask.size != frame_rgb.size:
        mask = mask.resize(frame_rgb.size, Image.LANCZOS)
    if feather:
        mask = mask.filter(ImageFilter.GaussianBlur(feather))
    a = np.asarray(mask).astype(np.float32) / 255.0
    rgb = np.asarray(frame_rgb).astype(np.float32)
    rgba = Image.fromarray(np.dstack([rgb.astype(np.uint8), (a * 255).astype(np.uint8)]), 'RGBA')
    alpha = np.asarray(rgba)[..., 3]
    ys, xs = np.where(alpha > 2)
    if len(xs) == 0:
        raise RuntimeError('人物遮罩为空，无法生成抠像——请换一帧或使用 --cutout 手动提供')
    box = (max(int(xs.min()) - 2, 0), max(int(ys.min()) - 2, 0),
           min(int(xs.max()) + 3, rgba.width), min(int(ys.max()) + 3, rgba.height))
    rgba.crop(box).save(out_path, optimize=True)


def ensure_assets(frame_path, workdir=None, cutout=None, force=False):
    """返回 {'band','cutout','workdir',...}；缓存到临时目录，随帧图指纹失效。"""
    frame_path = os.path.abspath(frame_path)
    if not os.path.exists(frame_path):
        raise FileNotFoundError('找不到帧图：' + frame_path)
    key = _frame_key(frame_path)
    base = os.path.abspath(workdir) if workdir else os.path.join(
        tempfile.gettempdir(), 'xhs-cover-design', key)
    os.makedirs(base, exist_ok=True)
    band_path = os.path.join(base, 'band_bg.png')
    cut_path = os.path.join(base, 'person_cutout.png')
    stamp = os.path.join(base, 'assets.json')
    cached_key = None
    if os.path.exists(stamp):
        try:
            cached_key = json.load(open(stamp, encoding='utf-8')).get('frame_key')
        except Exception:
            cached_key = None
    fresh = (not force) and cached_key == key
    frame_rgb = None
    if force or not fresh or not os.path.exists(band_path):
        frame_rgb = Image.open(frame_path).convert('RGB')
        build_band(frame_rgb, band_path)
    if cutout is None and (force or not fresh or not os.path.exists(cut_path)):
        if frame_rgb is None:
            frame_rgb = Image.open(frame_path).convert('RGB')
        mask_path = os.path.join(base, 'subject_mask.png')
        generate_mask(frame_path, mask_path)
        build_cutout(frame_rgb, mask_path, cut_path)
    cut_used = os.path.abspath(cutout) if cutout else cut_path
    if not os.path.exists(cut_used):
        raise FileNotFoundError('找不到抠像：' + cut_used)
    with Image.open(cut_used) as ci:
        cut_size = list(ci.size)
    with Image.open(band_path) as bi:
        band_size = list(bi.size)
    json.dump({'frame': frame_path, 'frame_key': key, 'cutout': cut_used,
               'cutout_size': cut_size, 'band': band_path, 'band_size': band_size},
              open(stamp, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    return {'workdir': base, 'band': band_path, 'cutout': cut_used,
            'cutout_size': cut_size, 'band_size': band_size, 'frame_key': key}


def main():
    ap = argparse.ArgumentParser(description='准备人像破框封面素材：人像透明抠像 + 无缝视频画面带')
    ap.add_argument('--frame', required=True, help='已选好的完整正面帧（16:9 最佳）')
    ap.add_argument('--outdir', required=True, help='素材输出目录')
    ap.add_argument('--cutout', default=None, help='可选：已有透明底人像 PNG；提供后跳过 Vision 抠像')
    ap.add_argument('--force', action='store_true', help='忽略缓存重新生成')
    args = ap.parse_args()
    meta = ensure_assets(args.frame, args.outdir, cutout=args.cutout, force=args.force)
    print(json.dumps(meta, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
