#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
小红书封面渲染器 · 七套配色 × 四种底部信息区形式

共同版式（锁定）：
  3:4 画布 1242x1660；纵向三段柔和渐变；顶部横向标题；
  中间完整视频帧（不抠图、不裁切人物、不美颜）放在圆角磨砂玻璃相框。

默认出图时四张共用同一配色、同一帧、同一标题与文案，只变底部信息区：
  classic   原版卡片（磨砂玻璃卡里的三行居中信息）
  bare      无框居中（短横线 + 三段文字直接落在渐变上）
  bareleft  无框左对齐（左侧强调色竖线 + 三段左对齐文字）
  hero      大字关键词（去掉卡片，把 highlight 关键词放大成第二视觉重心）

--layout 仍可单独控制顶部标题排版，供“标题三版式”的可选模式使用。
依赖：Python3 + Pillow + numpy；macOS 系统宋体 Songti SC。
"""
import argparse, json, os, re, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from cover_palettes import STYLE_PACKS, get_theme

CANVAS_W, CANVAS_H = 1242, 1660
INNER_W, INNER_H = 1010, 1524
INNER_X, INNER_Y = 116, 74
S = 2
SW, SH = INNER_W * S, INNER_H * S
SONG = '/System/Library/Fonts/Supplemental/Songti.ttc'

# 文字统一用同一个内容盒，保证标题 A/B/C 与底部四种形式的字号可比较。
CONTENT_LEFT = 72
CONTENT_RIGHT = 938
CONTENT_WIDTH = CONTENT_RIGHT - CONTENT_LEFT
BLEED_SCALE = 1.12  # 满版模式：内容整体以画布中心等比外扩的比例
LAYOUT_KEYS = ('center', 'left', 'stack', 'right')
LAYOUT_LABELS = {
    'center': '居中版',
    'left': '左对齐版',
    'stack': '双行标题版',
    'right': '右对齐版',
}
BOTTOM_STYLE_KEYS = ('classic', 'bare', 'bareleft', 'hero')
BOTTOM_LABELS = {
    'classic': '原版卡片',
    'bare': '无框居中',
    'bareleft': '无框左对齐',
    'hero': '大字关键词',
}

# ---------- 当前配色 token（由 set_theme 填充） ----------
C_CLOUD = C_MINT = C_MILK = C_OAT = C_CREAM = None
C_STOPS = None
C_GLASSMINT = C_INK = C_ACCENT = C_RIM_BOTTOM = None
C_SHADOW = C_OUTER_SHADOW = C_TEXT_SHADOW = None
C_TINT_PHOTO = C_TINT_INFO = None
C_ACCENT_BASE = None

# 锁定几何
PHOTO_OUTER = (30, 442, 980, 992)
PHOTO_RADIUS = 54
PHOTO_INNER = (48, 460, 962, 974)   # 914 x 514，完整 16:9 画幅
PHOTO_INNER_RADIUS = 36
INFO_OUTER = (30, 1068, 980, 1468)
INFO_RADIUS = 54


def sf(v):
    return int(round(v * S))


def hexstr(rgb):
    return '#%02X%02X%02X' % tuple(rgb)


def set_theme(name):
    """Load a palette's cover color tokens from cover_palettes."""
    global C_CLOUD, C_MINT, C_MILK, C_OAT, C_CREAM, C_STOPS
    global C_GLASSMINT, C_INK, C_ACCENT, C_RIM_BOTTOM
    global C_SHADOW, C_OUTER_SHADOW, C_TEXT_SHADOW, C_TINT_PHOTO, C_TINT_INFO
    global C_ACCENT_BASE
    t = get_theme(name)
    C_CLOUD = t['cloud']
    C_MINT = t['top']
    C_MILK = t['mid']
    C_OAT = t['bottom']
    C_STOPS = t['stops']
    C_CREAM = t['stops'][4]
    C_GLASSMINT = t['glass']
    C_RIM_BOTTOM = t['rim']
    C_INK = t['ink']
    C_ACCENT = t['accent']
    C_ACCENT_BASE = t['accent_base']
    C_SHADOW = t['shadow']
    C_OUTER_SHADOW = t['outer_shadow']
    C_TEXT_SHADOW = t['text_shadow']
    C_TINT_PHOTO = t['tint_photo']
    C_TINT_INFO = t['tint_info']


def bleed_background(scale=1.0, offset_x=0.0, offset_y=0.0):
    """满版渐变背景：按内容缩放/位移映射回内页坐标，延续渐变和柔光斑铺满画布。"""
    xlog = ((np.arange(CANVAS_W, dtype=np.float32) - offset_x) / scale)[None, :]
    ylog = ((np.arange(CANVAS_H, dtype=np.float32) - offset_y) / scale)[:, None]
    stops_pos = np.array([0.00, 0.18, 0.36, 0.50, 0.64, 0.82, 1.00], dtype=np.float32)
    stops_col = np.array(C_STOPS, dtype=np.float32) / 255.0
    yfrac = np.clip(ylog / float(INNER_H), 0, 1)[:, 0]
    rows = np.stack([np.interp(yfrac, stops_pos, stops_col[:, c]) for c in range(3)], axis=-1)
    bg = np.broadcast_to(rows[:, None, :], (CANVAS_H, CANVAS_W, 3)).astype(np.float32).copy()

    def blob_mix(img, color, cx, cy, rx, ry, strength):
        w = np.exp(-(((xlog - cx) / rx) ** 2 + ((ylog - cy) / ry) ** 2)) * strength
        return img * (1 - w[..., None]) + color[None, None, :] * w[..., None]

    white = np.array([1.0, 1.0, 1.0], dtype=np.float32)
    bg = blob_mix(bg, white, 170, 180, 430, 300, 0.09)
    bg = blob_mix(bg, np.array(C_MINT, dtype=np.float32) / 255.0, 860, 210, 380, 270, 0.07)
    bg = blob_mix(bg, np.array(C_CREAM, dtype=np.float32) / 255.0, 220, 1360, 400, 300, 0.07)
    bg = blob_mix(bg, white, 820, 1420, 320, 230, 0.05)
    return Image.fromarray((np.clip(bg, 0, 1) * 255).astype('uint8'), 'RGB')


# ---------- 基础工具 ----------
def grade(im, sat=0.84):
    """只做全画面轻度调色；不做人脸美颜/磨皮/美白。"""
    a = np.asarray(im).astype(np.float32) / 255.0
    lum = (0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2])[..., None]
    a = lum + (a - lum) * sat
    a = np.clip((a - 0.5) * 1.025 + 0.5, 0, 1)
    a = np.clip(a * 1.018 + 0.004, 0, 1)
    shadow = np.clip(1 - lum * 2.1, 0, 1)
    a[..., 2] += shadow[..., 0] * 0.022
    a[..., 0] -= shadow[..., 0] * 0.008
    return Image.fromarray((np.clip(a, 0, 1) * 255).round().astype('uint8'), 'RGB')


def rect_mask(box, radius):
    m = Image.new('L', (SW, SH), 0)
    ImageDraw.Draw(m).rounded_rectangle(tuple(sf(v) for v in box), radius=sf(radius), fill=255)
    return m


def add_shadow(base, mask, offset=(0, 12), blur=22, opacity=0.22, color=None):
    if color is None:
        color = C_SHADOW
    sh = Image.new('L', (SW, SH), 0)
    sh.paste(mask, (sf(offset[0]), sf(offset[1])))
    sh = sh.filter(ImageFilter.GaussianBlur(sf(blur)))
    a = np.asarray(sh).astype(np.float32) / 255.0 * opacity
    arr = np.asarray(base).astype(np.float32)
    c = np.array(color, dtype=np.float32)
    arr = arr * (1 - a[..., None]) + c[None, None, :] * a[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype('uint8'), 'RGB')


def frost_panel(base, mask, blur=16, tint=(244, 251, 253), tint_alpha=0.42):
    blurred = base.filter(ImageFilter.GaussianBlur(sf(blur)))
    under = np.asarray(base).astype(np.float32) / 255.0
    b = np.asarray(blurred).astype(np.float32) / 255.0
    m = np.asarray(mask).astype(np.float32) / 255.0
    tint = np.array(tint, dtype=np.float32) / 255.0
    glass = b * (1 - tint_alpha) + tint[None, None, :] * tint_alpha
    out = under * (1 - m[..., None]) + glass * m[..., None]
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype('uint8'), 'RGB')


# ---------- 画布全局坐标 ----------
Xlog = (np.arange(SW, dtype=np.float32) / S)[None, :]
Ylog = (np.arange(SH, dtype=np.float32) / S)[:, None]


def glass_finish(base, outer_mask, box, radius, inner_mask=None, inner_box=None,
                 inner_radius=None, ring_alpha=0.56, reflection=1.0,
                 outer_border_alpha=235, sheen_strength=0.085):
    arr = np.asarray(base).astype(np.float32) / 255.0
    om = np.asarray(outer_mask).astype(np.float32) / 255.0
    x0, y0, x1, y1 = box
    tx = np.clip((Xlog - x0) / (x1 - x0), 0, 1)
    ty = np.clip((Ylog - y0) / (y1 - y0), 0, 1)
    t = np.clip(0.58 * tx + 0.42 * ty, 0, 1)
    c_top = np.array([1.0, 1.0, 1.0], dtype=np.float32)
    c_bot = np.array(C_RIM_BOTTOM, dtype=np.float32) / 255.0
    rim_col = c_top[None, None, :] * (1 - t[..., None]) + c_bot[None, None, :] * t[..., None]
    if inner_mask is not None:
        im = np.asarray(inner_mask).astype(np.float32) / 255.0
        ring = om * (1 - im)
        ra = ring * ring_alpha * (1.18 - 0.38 * t)
        arr = arr * (1 - ra[..., None]) + rim_col * ra[..., None]
    else:
        ring = om
        ra = ring * (0.05 + 0.06 * (1 - t))
        arr = arr * (1 - ra[..., None]) + rim_col * ra[..., None]
    # 玻璃斜向反光 + 顶部柔光
    s_rel = (Xlog - x0) + 0.62 * (Ylog - y0)
    span = (x1 - x0) + 0.62 * (y1 - y0)
    c1, c2 = 0.255 * span, 0.325 * span
    stripe = np.exp(-((s_rel - c1) / 36.0) ** 2) * 0.20 + np.exp(-((s_rel - c2) / 11.0) ** 2) * 0.10
    sheen = np.clip(1.0 - (Ylog - y0) / ((y1 - y0) * 0.46), 0, 1) * sheen_strength
    refl = (stripe + sheen) * om * reflection
    arr = arr * (1 - refl[..., None]) + 1.0 * refl[..., None]
    base2 = Image.fromarray((np.clip(arr, 0, 1) * 255).astype('uint8'), 'RGB')
    layer = Image.new('RGBA', (SW, SH), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    outer = tuple(sf(v) for v in (x0, y0, x1, y1))
    d.rounded_rectangle(outer, radius=sf(radius), outline=(255, 255, 255, outer_border_alpha), width=sf(2.4))
    if inner_box is not None:
        ib = tuple(sf(v) for v in inner_box)
        d.rounded_rectangle(ib, radius=sf(inner_radius), outline=(255, 255, 255, 155), width=sf(1.5))
    else:
        ib = tuple(sf(v) for v in (x0 + 4, y0 + 4, x1 - 4, y1 - 4))
        d.rounded_rectangle(ib, radius=sf(max(radius - 4, 2)), outline=(255, 255, 255, 92), width=sf(1.2))
    return Image.alpha_composite(base2.convert('RGBA'), layer).convert('RGB')


# ---------- 完整帧放置（不抠图） ----------
def make_photo_view(frame_rgb, target_w_px, target_h_px, blur_r):
    """完整图片 contain 到玻璃卡内部；非16:9时用同图虚化填充两侧，绝不裁切人物。"""
    fw, fh = frame_rgb.size
    sc = max(target_w_px / fw, target_h_px / fh)
    cw, ch = max(target_w_px, round(fw * sc)), max(target_h_px, round(fh * sc))
    cov = frame_rgb.resize((cw, ch), Image.LANCZOS)
    left, top = (cw - target_w_px) // 2, (ch - target_h_px) // 2
    cov = cov.crop((left, top, left + target_w_px, top + target_h_px))
    cov = cov.filter(ImageFilter.GaussianBlur(blur_r))
    cov = Image.blend(cov, Image.new('RGB', cov.size, C_MINT), 0.22)
    sc2 = min(target_w_px / fw, target_h_px / fh)
    nw, nh = max(1, round(fw * sc2)), max(1, round(fh * sc2))
    cont = frame_rgb.resize((nw, nh), Image.LANCZOS)
    cov.paste(cont, ((target_w_px - nw) // 2, (target_h_px - nh) // 2))
    return cov


# ---------- 字体与文字 ----------
def font(size_px, index=0):
    return ImageFont.truetype(SONG, size_px, index=index)


def fit_font(lines, index, start_size, min_size, max_width):
    """在宽度上限内寻找最大字号（逻辑像素）。"""
    size = int(start_size)
    while size >= min_size:
        f = font(sf(size), index)
        tmp = ImageDraw.Draw(Image.new('RGB', (8, 8)))
        if all(tmp.textlength(line, font=f) <= sf(max_width) for line in lines):
            return f, size, tmp
        size -= 2
    return font(sf(min_size), index), min_size, ImageDraw.Draw(Image.new('RGB', (8, 8)))


def text_layer():
    return Image.new('RGBA', (SW, SH), (0, 0, 0, 0))


def line_center_draw(draw, cx, cy, text, fnt, fill):
    bb = draw.textbbox((0, 0), text, font=fnt)
    w = bb[2] - bb[0]
    y = sf(cy) - (bb[1] + bb[3]) / 2
    draw.text((sf(cx) - w / 2 - bb[0], y), text, font=fnt, fill=fill)


def line_left_draw(draw, x, cy, text, fnt, fill):
    bb = draw.textbbox((0, 0), text, font=fnt)
    y = sf(cy) - (bb[1] + bb[3]) / 2
    draw.text((sf(x) - bb[0], y), text, font=fnt, fill=fill)


def line_right_draw(draw, x, cy, text, fnt, fill):
    bb = draw.textbbox((0, 0), text, font=fnt)
    y = sf(cy) - (bb[1] + bb[3]) / 2
    draw.text((sf(x) - bb[2], y), text, font=fnt, fill=fill)


def draw_aligned(draw, align, text, cy, fnt, fill):
    if align == 'left':
        line_left_draw(draw, CONTENT_LEFT, cy, text, fnt, fill)
    elif align == 'right':
        line_right_draw(draw, CONTENT_RIGHT, cy, text, fnt, fill)
    else:
        line_center_draw(draw, INNER_W / 2, cy, text, fnt, fill)


def draw_rich_line(poster, draw, text, highlight, x, cy, fnt, align='center', fill_alpha=255,
                   text_color=None, accent_color=None, pill_fill=None, pill_alpha=165,
                   pill_pad_x=12, pill_pad_y=8, pill_radius=18):
    """Draw one line of insight text, optionally with the glass highlight capsule."""
    if not text:
        return poster
    if text_color is None:
        text_color = C_INK
    if accent_color is None:
        accent_color = C_ACCENT
    if pill_fill is None:
        pill_fill = C_GLASSMINT
    bb = draw.textbbox((0, 0), text, font=fnt)
    fy = sf(cy) - (bb[1] + bb[3]) / 2
    total = draw.textlength(text, font=fnt)
    if align == 'left':
        fx = sf(x)
    elif align == 'right':
        fx = sf(x) - total
    else:
        fx = sf(x) - total / 2
    hl = (highlight or '').strip()
    if hl and hl in text:
        idx = text.index(hl)
        pre, mid, suf = text[:idx], hl, text[idx + len(hl):]
        xpre = fx
        xmid = xpre + draw.textlength(pre, font=fnt)
        xsuf = xmid + draw.textlength(mid, font=fnt)
        hb = draw.textbbox((xmid, fy), mid, font=fnt)
        pill = Image.new('RGBA', (SW, SH), (0, 0, 0, 0))
        pd = ImageDraw.Draw(pill)
        pad_x, pad_y = sf(pill_pad_x), sf(pill_pad_y)
        pd.rounded_rectangle((hb[0] - pad_x, hb[1] - pad_y, hb[2] + pad_x, hb[3] + pad_y),
                             radius=sf(pill_radius), fill=(*pill_fill, pill_alpha),
                             outline=(255, 255, 255, 170), width=sf(1.4))
        poster = Image.alpha_composite(poster.convert('RGBA'), pill).convert('RGB')
        draw.text((xpre, fy), pre, font=fnt, fill=(*text_color, fill_alpha))
        draw.text((xmid, fy), mid, font=fnt, fill=(*accent_color, fill_alpha))
        draw.text((xsuf, fy), suf, font=fnt, fill=(*text_color, fill_alpha))
    else:
        draw.text((fx, fy), text, font=fnt, fill=(*text_color, fill_alpha))
    return poster


def composite_with_shadow(base, layer, blur=4.0, offset=(2, 3), shadow_color=None, shadow_alpha=0.45):
    if shadow_color is None:
        shadow_color = (*C_TEXT_SHADOW, 55)
    sh = Image.new('RGBA', (SW, SH), shadow_color)
    a = layer.getchannel('A')
    sh.putalpha(a.point(lambda p: int(p * shadow_alpha)))
    sh = sh.filter(ImageFilter.GaussianBlur(sf(blur)))
    shifted = Image.new('RGBA', (SW, SH), (0, 0, 0, 0))
    shifted.paste(sh, (sf(offset[0]), sf(offset[1])))
    out = Image.alpha_composite(base.convert('RGBA'), shifted)
    return Image.alpha_composite(out, layer).convert('RGB')


def split_lines(text):
    return [x.strip() for x in re.split(r'[|\n]', text or '') if x.strip()]


_CLOSING = '，。！？、；：）》】」』”’…,.!?;:)]}'
_OPENING = '（(《【「『“‘'
_ASCII_WORD = re.compile(r'[A-Za-z0-9]+(?:[.+#\-_/%][A-Za-z0-9]+)*')


def _visible_count(s):
    return sum(1 for ch in s if ch.isalnum())


def _measure(text):
    f = font(sf(132), 0)
    tmp = ImageDraw.Draw(Image.new('RGB', (8, 8)))
    return float(tmp.textlength(text, font=f))


def split_headline_for_stack(text):
    """Try to split one headline into two horizontal lines, returning [left, right] or None.

    - Prefer a space boundary.
    - Otherwise split between Chinese characters / Latin-words, avoiding punctuation
      at the start of a line and opening punctuation at the end of a line.
    - Never split a single Latin word or leave fewer than two visible characters on a line.
    """
    text = (text or '').strip()
    if not text:
        return None
    if len(split_lines(text)) > 1:
        return None

    # 1) whitespace boundary
    cands = []
    for i, ch in enumerate(text):
        if ch.isspace():
            left, right = text[:i].strip(), text[i:].strip()
            if left and right and _visible_count(left) >= 2 and _visible_count(right) >= 2:
                cands.append((abs(_measure(left) - _measure(right)), left, right))
    if cands:
        return list(min(cands)[1:])

    # 2) token boundary: keep Latin/digit words intact, each CJK char is a unit.
    units = []
    pos = 0
    while pos < len(text):
        m = _ASCII_WORD.match(text, pos)
        if m:
            units.append(m.group(0))
            pos = m.end()
        else:
            if text[pos].isspace():
                pos += 1
                continue
            units.append(text[pos])
            pos += 1
    if len(units) < 4:
        return None

    cands = []
    for k in range(1, len(units)):
        left = ''.join(units[:k]).strip()
        right = ''.join(units[k:]).strip()
        if not left or not right:
            continue
        if _visible_count(left) < 2 or _visible_count(right) < 2:
            continue
        if left[-1] in _OPENING or right[0] in _CLOSING:
            continue
        # prefer a boundary adjacent to a complete Latin word / number
        ascii_bonus = 0.35 * min(_measure(left), _measure(right)) if units[k-1].isascii() and any(c.isalnum() for c in units[k-1]) else 0
        score = abs(_measure(left) - _measure(right)) - ascii_bonus
        cands.append((score, left, right))
    if not cands:
        return None
    best = min(cands)
    return [best[1], best[2]]


def resolve_layout(layout, headline):
    """Resolve requested layout into effective alignment, headline lines and fallback."""
    lines = split_lines(headline)
    if not lines:
        raise ValueError('--headline 不能为空')
    if len(lines) > 2:
        lines = [lines[0], ''.join(lines[1:])]
    if layout == 'stack':
        if len(lines) == 1:
            split = split_headline_for_stack(lines[0])
            if split:
                return {'layout_requested': 'stack', 'layout_effective': 'stack',
                        'align': 'center', 'lines': split, 'fallback': False}
            return {'layout_requested': 'stack', 'layout_effective': 'right',
                    'align': 'right', 'lines': lines, 'fallback': True}
        return {'layout_requested': 'stack', 'layout_effective': 'stack',
                'align': 'center', 'lines': lines, 'fallback': False}
    return {'layout_requested': layout, 'layout_effective': layout,
            'align': layout, 'lines': lines, 'fallback': False}


# ---------- 渲染 ----------
def render(args):
    set_theme(args.style_pack)
    if not os.path.exists(args.frame):
        raise FileNotFoundError(f'找不到帧图：{args.frame}')
    if not os.path.exists(SONG):
        raise FileNotFoundError('缺少 macOS 宋体 /System/Library/Fonts/Supplemental/Songti.ttc')
    frame = Image.open(args.frame).convert('RGB')
    frame = grade(frame)  # 只做正常全图调色，不做任何美颜

    resolved = resolve_layout(args.layout, args.headline)
    layout = resolved['layout_effective']
    align = resolved['align']
    head_lines = resolved['lines']

    # 1) 柔和纵向三段渐变（颜色来自所选配色包）
    stops_pos = np.array([0.00, 0.18, 0.36, 0.50, 0.64, 0.82, 1.00], dtype=np.float32)
    stops_col = np.array(C_STOPS, dtype=np.float32) / 255.0
    yfrac = np.clip(Ylog / float(INNER_H), 0, 1)[:, 0]
    rows = np.stack([np.interp(yfrac, stops_pos, stops_col[:, c]) for c in range(3)], axis=-1)
    bg = np.broadcast_to(rows[:, None, :], (SH, SW, 3)).astype(np.float32).copy()

    def blob_mix(img, color, cx, cy, rx, ry, strength):
        w = np.exp(-(((Xlog - cx) / rx) ** 2 + ((Ylog - cy) / ry) ** 2)) * strength
        return img * (1 - w[..., None]) + color[None, None, :] * w[..., None]

    white = np.array([1.0, 1.0, 1.0], dtype=np.float32)
    bg = blob_mix(bg, white, 170, 180, 430, 300, 0.09)
    bg = blob_mix(bg, np.array(C_MINT, dtype=np.float32) / 255.0, 860, 210, 380, 270, 0.07)
    bg = blob_mix(bg, np.array(C_CREAM, dtype=np.float32) / 255.0, 220, 1360, 400, 300, 0.07)
    bg = blob_mix(bg, white, 820, 1420, 320, 230, 0.05)
    poster = Image.fromarray((np.clip(bg, 0, 1) * 255).astype('uint8'), 'RGB')

    # 2) 中间完整画面玻璃卡
    pm_out = rect_mask(PHOTO_OUTER, PHOTO_RADIUS)
    pm_in = rect_mask(PHOTO_INNER, PHOTO_INNER_RADIUS)
    poster = add_shadow(poster, pm_out, offset=(0, 16), blur=25, opacity=0.24)
    poster = frost_panel(poster, pm_out, blur=18, tint=C_TINT_PHOTO, tint_alpha=0.42)
    tw, th = sf(PHOTO_INNER[2] - PHOTO_INNER[0]), sf(PHOTO_INNER[3] - PHOTO_INNER[1])
    photo = make_photo_view(frame, tw, th, sf(14))
    px0, py0 = sf(PHOTO_INNER[0]), sf(PHOTO_INNER[1])
    poster.paste(photo, (px0, py0), pm_in.crop((px0, py0, px0 + tw, py0 + th)))
    poster = glass_finish(poster, pm_out, PHOTO_OUTER, PHOTO_RADIUS,
                          inner_mask=pm_in, inner_box=PHOTO_INNER, inner_radius=PHOTO_INNER_RADIUS,
                          ring_alpha=0.63, reflection=0.72, outer_border_alpha=245, sheen_strength=0.065)

    # 3) 底部信息区：原版是玻璃卡；无框 / 色条方案在这里跳过卡片
    bottom_style = getattr(args, 'bottom_style', 'classic')
    if bottom_style not in ('bare', 'bareleft', 'hero'):
        im_out = rect_mask(INFO_OUTER, INFO_RADIUS)
        poster = add_shadow(poster, im_out, offset=(0, 13), blur=23, opacity=0.21)
        poster = frost_panel(poster, im_out, blur=18, tint=C_TINT_INFO, tint_alpha=0.45)
        poster = glass_finish(poster, im_out, INFO_OUTER, INFO_RADIUS, inner_mask=None,
                              ring_alpha=0.0, reflection=0.92, outer_border_alpha=232, sheen_strength=0.085)

    # 4) 顶部横向标题
    meta = {
        'style_pack': args.style_pack,
        'layout_requested': resolved['layout_requested'],
        'layout_effective': layout,
        'layout_label': LAYOUT_LABELS[layout],
        'align': align,
        'fallback': resolved['fallback'],
        'headline_lines': head_lines,
    }
    if args.kicker.strip():
        lines = split_lines(args.kicker)
        f_kick, sz, d0 = fit_font(lines, 6, 30, 22, 760)
        tl = text_layer(); d = ImageDraw.Draw(tl)
        draw_aligned(d, align, lines[0], 62, f_kick, (*C_ACCENT, 195))
        poster = composite_with_shadow(poster, tl, blur=1.8, offset=(1, 2), shadow_color=(*C_TEXT_SHADOW, 45), shadow_alpha=0.10)
        meta['kicker_px'] = sz

    two_line = len(head_lines) > 1
    if not two_line:
        f_head, sz_head, d0 = fit_font(head_lines, 0, 196, 56, CONTENT_WIDTH)
        head_ys = [190]
        sub_y, sub_cap, sub_min = 346, 86, 46
    else:
        f_head, sz_head, d0 = fit_font(head_lines, 0, 128, 64, CONTENT_WIDTH)
        head_ys = [150, 278]
        sub_y, sub_cap, sub_min = 385, 72, 40
    tl = text_layer(); d = ImageDraw.Draw(tl)
    for line, yy in zip(head_lines, head_ys):
        draw_aligned(d, align, line, yy, f_head, (*C_INK, 255))
    poster = composite_with_shadow(poster, tl, blur=3.2, offset=(2, 3), shadow_color=(*C_TEXT_SHADOW, 85), shadow_alpha=0.20)
    meta['headline_px'] = sz_head

    if args.subhead.strip():
        sub_lines = split_lines(args.subhead)[:1]
        f_sub, sz_sub, d0 = fit_font(sub_lines, 1, sub_cap, sub_min, CONTENT_WIDTH)
        tl = text_layer(); d = ImageDraw.Draw(tl)
        draw_aligned(d, align, sub_lines[0], sub_y, f_sub, (*C_ACCENT, 252))
        poster = composite_with_shadow(poster, tl, blur=2.2, offset=(1, 2), shadow_color=(*C_TEXT_SHADOW, 55), shadow_alpha=0.14)
        meta['subhead_px'] = sz_sub

    # 5) 底部信息卡：小标签 + 主金句/公式（关键词高亮）+ 辅助金句
    bottom_style = getattr(args, 'bottom_style', 'classic')
    meta['bottom_style'] = bottom_style
    meta['bottom_label'] = BOTTOM_LABELS[bottom_style]
    tl = text_layer(); d = ImageDraw.Draw(tl)
    if bottom_style == 'classic':
        if args.tag.strip():
            f_tagkick, sz_tagk, d0 = fit_font([args.tag], 6, 30, 22, 800)
            draw_aligned(d, align, args.tag, 1194, f_tagkick, (*C_INK, 188))
            meta['tag_px'] = sz_tagk
        if args.insight.strip():
            insight = args.insight.strip()
            f_ins, sz_ins, d0 = fit_font([insight], 0, 80, 44, 866)
            fullbb = d.textbbox((0, 0), insight, font=f_ins)
            fy = sf(1272) - (fullbb[1] + fullbb[3]) / 2
            total = d.textlength(insight, font=f_ins)
            if align == 'left':
                fx = sf(CONTENT_LEFT)
            elif align == 'right':
                fx = sf(CONTENT_RIGHT) - total
            else:
                fx = sf(INNER_W / 2) - total / 2
            hl = (args.highlight or '').strip()
            if hl and hl in insight:
                idx = insight.index(hl)
                pre, mid, suf = insight[:idx], hl, insight[idx + len(hl):]
                xpre = fx
                xmid = xpre + d.textlength(pre, font=f_ins)
                xsuf = xmid + d.textlength(mid, font=f_ins)
                hb = d.textbbox((xmid, fy), mid, font=f_ins)
                pill = Image.new('RGBA', (SW, SH), (0, 0, 0, 0)); pd = ImageDraw.Draw(pill)
                pad_x, pad_y = sf(12), sf(8)
                pd.rounded_rectangle((hb[0] - pad_x, hb[1] - pad_y, hb[2] + pad_x, hb[3] + pad_y),
                                     radius=sf(18), fill=(*C_GLASSMINT, 165), outline=(255, 255, 255, 170), width=sf(1.4))
                poster = Image.alpha_composite(poster.convert('RGBA'), pill).convert('RGB')
                d.text((xpre, fy), pre, font=f_ins, fill=(*C_INK, 255))
                d.text((xmid, fy), mid, font=f_ins, fill=(*C_ACCENT, 255))
                d.text((xsuf, fy), suf, font=f_ins, fill=(*C_INK, 255))
                meta['highlight'] = mid
            else:
                d.text((fx, fy), insight, font=f_ins, fill=(*C_INK, 255))
            meta['insight_px'] = sz_ins
        if args.quote.strip():
            f_q, sz_q, d0 = fit_font([args.quote], 6, 32, 20, CONTENT_WIDTH)
            draw_aligned(d, align, args.quote, 1350, f_q, (*C_INK, 198))
            meta['quote_px'] = sz_q

    elif bottom_style == 'bare':
        rule = Image.new('RGBA', (SW, SH), (0, 0, 0, 0))
        rd = ImageDraw.Draw(rule)
        rd.rounded_rectangle((sf(INNER_W / 2 - 42), sf(1116), sf(INNER_W / 2 + 42), sf(1121)),
                             radius=sf(2.5), fill=(*C_ACCENT, 170))
        poster = Image.alpha_composite(poster.convert('RGBA'), rule).convert('RGB')
        if args.tag.strip():
            f_tag, sz_tag, _ = fit_font([args.tag], 6, 30, 22, 800)
            line_center_draw(d, INNER_W / 2, 1178, args.tag, f_tag, (*C_ACCENT, 220))
            meta['tag_px'] = sz_tag
        if args.insight.strip():
            f_ins, sz_ins, _ = fit_font([args.insight.strip()], 0, 80, 44, 866)
            poster = draw_rich_line(poster, d, args.insight.strip(), args.highlight,
                                    INNER_W / 2, 1284, f_ins, align='center')
            meta['insight_px'] = sz_ins
        if args.quote.strip():
            f_q, sz_q, _ = fit_font([args.quote.strip()], 6, 32, 20, 866)
            line_center_draw(d, INNER_W / 2, 1372, args.quote.strip(), f_q, (*C_INK, 198))
            meta['quote_px'] = sz_q

    elif bottom_style == 'bareleft':
        bar = Image.new('RGBA', (SW, SH), (0, 0, 0, 0))
        bd = ImageDraw.Draw(bar)
        bd.rounded_rectangle((sf(74), sf(1110), sf(78), sf(1396)), radius=sf(2), fill=(*C_ACCENT, 210))
        poster = Image.alpha_composite(poster.convert('RGBA'), bar).convert('RGB')
        left_x = 112
        if args.tag.strip():
            f_tag, sz_tag, _ = fit_font([args.tag], 6, 28, 20, 820)
            line_left_draw(d, left_x, 1150, args.tag, f_tag, (*C_ACCENT, 220))
            meta['tag_px'] = sz_tag
        if args.insight.strip():
            f_ins, sz_ins, _ = fit_font([args.insight.strip()], 0, 80, 44, 820)
            poster = draw_rich_line(poster, d, args.insight.strip(), args.highlight,
                                    left_x, 1246, f_ins, align='left')
            meta['insight_px'] = sz_ins
        if args.quote.strip():
            f_q, sz_q, _ = fit_font([args.quote.strip()], 6, 30, 20, 820)
            line_left_draw(d, left_x, 1352, args.quote.strip(), f_q, (*C_INK, 200))
            meta['quote_px'] = sz_q

    elif bottom_style == 'hero':
        paint_rule = True
        if paint_rule:
            rule = Image.new('RGBA', (SW, SH), (0, 0, 0, 0))
            rd = ImageDraw.Draw(rule)
            rd.rounded_rectangle((sf(INNER_W / 2 - 42), sf(1096), sf(INNER_W / 2 + 42), sf(1101)),
                                 radius=sf(2.5), fill=(*C_ACCENT, 150))
            poster = Image.alpha_composite(poster.convert('RGBA'), rule).convert('RGB')
        insight = args.insight.strip()
        hl = (args.highlight or '').strip()
        if hl and hl in insight and insight.endswith(hl):
            idx = insight.index(hl)
            prefix = insight[:idx].strip()
            if args.tag.strip():
                f_tag, sz_tag, _ = fit_font([args.tag], 6, 28, 20, 800)
                line_center_draw(d, INNER_W / 2, 1152, args.tag, f_tag, (*C_ACCENT, 215))
                meta['tag_px'] = sz_tag
            if prefix:
                f_pre, sz_pre, _ = fit_font([prefix], 0, 64, 40, 866)
                poster = draw_rich_line(poster, d, prefix, '', INNER_W / 2, 1228, f_pre,
                                        align='center', text_color=C_INK)
                meta['prefix_px'] = sz_pre
            f_hero, sz_hero, _ = fit_font([hl], 0, 150, 88, 866)
            poster = draw_rich_line(poster, d, hl, hl, INNER_W / 2, 1343, f_hero,
                                    align='center', text_color=C_ACCENT,
                                    accent_color=C_ACCENT, pill_fill=C_GLASSMINT, pill_alpha=180,
                                    pill_pad_x=16, pill_pad_y=12, pill_radius=28)
            meta['hero_px'] = sz_hero
            if args.quote.strip():
                f_q, sz_q, _ = fit_font([args.quote.strip()], 6, 30, 20, 866)
                line_center_draw(d, INNER_W / 2, 1464, args.quote.strip(), f_q, (*C_INK, 198))
                meta['quote_px'] = sz_q
        else:
            # fallback: no keyword to enlarge, use the clean borderless version
            if args.tag.strip():
                f_tag, sz_tag, _ = fit_font([args.tag], 6, 30, 22, 800)
                line_center_draw(d, INNER_W / 2, 1178, args.tag, f_tag, (*C_ACCENT, 220))
                meta['tag_px'] = sz_tag
            if insight:
                f_ins, sz_ins, _ = fit_font([insight], 0, 80, 44, 866)
                poster = draw_rich_line(poster, d, insight, args.highlight, INNER_W / 2, 1284, f_ins,
                                        align='center')
                meta['insight_px'] = sz_ins
            if args.quote.strip():
                f_q, sz_q, _ = fit_font([args.quote.strip()], 6, 32, 20, 866)
                line_center_draw(d, INNER_W / 2, 1372, args.quote.strip(), f_q, (*C_INK, 198))
                meta['quote_px'] = sz_q

    poster = composite_with_shadow(poster, tl, blur=2.4, offset=(1, 2), shadow_color=(*C_TEXT_SHADOW, 65), shadow_alpha=0.14)

    # 6) 组装 1242×1660 满版成品：内容以画布中心为原点等比外扩，渐变背景铺满画布；
    #    不保留外层白底、圆角纸边或外投影。
    poster_base = poster.resize((INNER_W, INNER_H), Image.LANCZOS)
    scaled_w = int(round(INNER_W * BLEED_SCALE))
    scaled_h = int(round(INNER_H * BLEED_SCALE))
    poster_scaled = poster_base.resize((scaled_w, scaled_h), Image.LANCZOS)
    offset_x = (CANVAS_W - scaled_w) // 2
    offset_y = (CANVAS_H - scaled_h) // 2
    out = bleed_background(BLEED_SCALE, offset_x, offset_y)
    out.paste(poster_scaled, (offset_x, offset_y))

    base = os.path.splitext(args.out)[0]
    os.makedirs(os.path.dirname(os.path.abspath(base)), exist_ok=True)
    jpg = base + '.jpg'; png = base + '.png'
    out.save(jpg, quality=95, subsampling=0, optimize=True)
    out.save(png, optimize=True)
    if getattr(args, 'thumb', False):
        out.resize((311, 415), Image.LANCZOS).save(base + '_缩略预览.jpg', quality=92, subsampling=0, optimize=True)
    meta.update({
        'out_jpg': os.path.abspath(jpg), 'out_png': os.path.abspath(png),
        'canvas': 'full_bleed',
        'content_scale': BLEED_SCALE,
        'colors': {
            'top': hexstr(C_MINT), 'mid': hexstr(C_MILK), 'bottom': hexstr(C_OAT),
            'glass': hexstr(C_GLASSMINT), 'accent_base': hexstr(C_ACCENT_BASE),
            'ink': hexstr(C_INK), 'accent': hexstr(C_ACCENT),
        },
    })
    print(json.dumps(meta, ensure_ascii=False))
    return meta


def main():
    ap = argparse.ArgumentParser(description='渲染七套配色 × 四种底部信息区形式的玻璃横版小红书封面')
    ap.add_argument('--style-pack', required=True, choices=STYLE_PACKS,
                    help='配色包：海盐蓝 / 雾玫粉 / 杏桃香槟 / 薰衣月砂 / 森雾亚麻 / 晴空柔黄 / 竹月茶金')
    ap.add_argument('--layout', required=True, choices=LAYOUT_KEYS,
                    help='center=居中标准；left=左对齐；stack=双行标题（不适合时自动右对齐）；right=右对齐')
    ap.add_argument('--bottom-style', default='classic', choices=BOTTOM_STYLE_KEYS,
                    help='底部形式：classic=原版卡片；bare=无框居中；bareleft=无框左对齐；hero=大字关键词（highlight 需在 insight 末尾）')
    ap.add_argument('--frame', required=True, help='已选好的完整正面帧 PNG/JPG（不抠图）')
    ap.add_argument('--headline', required=True, help='主标题；一般传不带换行的完整主标题，stack 自动拆分两行')
    ap.add_argument('--subhead', default='', help='副标题（横向排版；留空则不加）')
    ap.add_argument('--kicker', default='', help='顶部小眉题，如「一条视频看懂」（可留空）')
    ap.add_argument('--tag', default='', help='底部信息卡小标签，如「AI 智能体 · HARNESS」')
    ap.add_argument('--insight', default='', help='底部金句/公式主行（可含 highlight 关键词）')
    ap.add_argument('--highlight', default='', help='insight 中用玻璃胶囊强调的关键词')
    ap.add_argument('--quote', default='', help='底部辅助金句（小字）')
    ap.add_argument('--out', required=True, help='输出文件名（带不带 .jpg 均可；会同时输出 .jpg 和 .png）')
    ap.add_argument('--thumb', action='store_true', help='同时输出 311x415 缩略预览')
    args = ap.parse_args()
    render(args)


if __name__ == '__main__':
    main()
