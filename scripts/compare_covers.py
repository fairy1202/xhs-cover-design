#!/usr/bin/env python3
"""把多张封面拼成一张选择对比图（默认四选一，同风格，只变底部信息区）。
用法：
  python3 compare_covers.py --inputs A.jpg B.jpg C.jpg D.jpg --labels "A｜原版卡片" "B｜无框居中" "C｜无框左对齐" "D｜大字关键词" --out 四选一对比.jpg
"""
import argparse, os
from PIL import Image, ImageDraw, ImageFont

SONG = '/System/Library/Fonts/Supplemental/Songti.ttc'

def load_font(size, index=0):
    try: return ImageFont.truetype(SONG, size, index=index)
    except Exception: return ImageFont.load_default()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--inputs', nargs='+', required=True)
    ap.add_argument('--labels', nargs='*', default=[])
    ap.add_argument('--out', required=True)
    ap.add_argument('--title', default='封面四选一')
    ap.add_argument('--note', default='同配色 · 同画面 · 同文案，仅底部信息区形式不同')
    args = ap.parse_args()
    n = len(args.inputs)
    if n < 1: raise SystemExit('至少一张图')
    tw, th = 345, 460
    gap, margin, top, bottom = 26, 34, 118, 108
    W = margin*2 + n*tw + (n-1)*gap
    H = top + th + bottom
    canvas = Image.new('RGB', (W, H), (248, 246, 240))
    d = ImageDraw.Draw(canvas)
    f_title = load_font(40, 0)
    f_label = load_font(24, 1)
    f_note = load_font(22, 6)
    # 标题居中
    bb = d.textbbox((0,0), args.title, font=f_title)
    d.text(((W-(bb[2]-bb[0]))/2-bb[0], 26-(bb[1]+bb[3])/2), args.title, font=f_title, fill=(34,59,77))
    for i, p in enumerate(args.inputs):
        im = Image.open(p).convert('RGB').resize((tw, th), Image.LANCZOS)
        x = margin + i*(tw+gap)
        y = top
        # 轻阴影
        shadow = Image.new('RGBA', (tw+20, th+20), (0,0,0,0))
        sd = ImageDraw.Draw(shadow)
        sd.rounded_rectangle((10, 10, tw+10, th+10), radius=14, fill=(41,69,89,38))
        from PIL import ImageFilter
        shadow = shadow.filter(ImageFilter.GaussianBlur(8))
        canvas.paste(shadow, (x-10, y-6), shadow)
        canvas.paste(im, (x, y))
        label = args.labels[i] if i < len(args.labels) else chr(65+i)
        if not label.startswith(chr(65+i)):
            label = f'{chr(65+i)}｜{label}'
        bb = d.textbbox((0,0), label, font=f_label)
        d.text((x+(tw-(bb[2]-bb[0]))/2-bb[0], y+th+24), label, font=f_label, fill=(34,59,77))
    if args.note:
        bb = d.textbbox((0,0), args.note, font=f_note)
        d.text(((W-(bb[2]-bb[0]))/2-bb[0], H-42), args.note, font=f_note, fill=(87,111,126))
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    canvas.save(args.out, quality=94, subsampling=0, optimize=True)
    print(os.path.abspath(args.out))

if __name__ == '__main__':
    main()
