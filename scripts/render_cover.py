#!/usr/bin/env python3
"""
小红书封面渲染器 · 薄荷奶白玻璃横向标题方案（锁定样式）

固定版式：
  3:4 画布 1242x1660；浅薄荷青→奶白→暖燕麦渐变；上方横向大标题；
  中间完整视频帧（不抠图、不裁切人物）放在圆角磨砂玻璃卡里；
  底部是磨砂玻璃金句/公式卡。

依赖：Python3 + Pillow + numpy；macOS 系统宋体 Songti SC。
"""
import argparse, json, os, re, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

CANVAS_W, CANVAS_H = 1242, 1660
INNER_W, INNER_H = 1010, 1524
INNER_X, INNER_Y = 116, 74
S = 2
SW, SH = INNER_W * S, INNER_H * S
SONG = '/System/Library/Fonts/Supplemental/Songti.ttc'

# ---------- 锁定配色 ----------
# 参考渐变：浅薄荷青 #DFEEEB → 奶白 #F7F8F1 → 暖燕麦 #F2EADF
C_CLOUD     = (253, 253, 250)  # FDFDFA 奶油白外框 / 玻璃高光
C_MINT      = (223, 238, 235)  # DFEEEB 顶部浅薄荷青
C_MILK      = (247, 248, 241)  # F7F8F1 中段奶白
C_CREAM     = (248, 243, 233)  # F8F3E9 奶油米
C_OAT       = (242, 234, 223)  # F2EADF 底部暖燕麦
C_GLASSMINT = (205, 228, 223)  # CDE4DF 浅薄荷玻璃胶囊 / 玻璃反光
C_INK       = (35, 66, 71)     # 234247 深松石墨绿
C_ACCENT    = (47, 108, 114)   # 2F6C72 深薄荷青强调色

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

def add_shadow(base, mask, offset=(0, 12), blur=22, opacity=0.22, color=(58, 92, 94)):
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
    c_bot = np.array([198, 224, 219], dtype=np.float32) / 255.0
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
    # 覆盖式虚化底（仅在非目标比例时可见）
    sc = max(target_w_px / fw, target_h_px / fh)
    cw, ch = max(target_w_px, round(fw * sc)), max(target_h_px, round(fh * sc))
    cov = frame_rgb.resize((cw, ch), Image.LANCZOS)
    left, top = (cw - target_w_px) // 2, (ch - target_h_px) // 2
    cov = cov.crop((left, top, left + target_w_px, top + target_h_px))
    cov = cov.filter(ImageFilter.GaussianBlur(blur_r))
    cov = Image.blend(cov, Image.new('RGB', cov.size, C_MINT), 0.22)
    # 完整图片 contain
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

def composite_with_shadow(base, layer, blur=4.0, offset=(2, 3), shadow_color=(32, 58, 63, 55), shadow_alpha=0.45):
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

# ---------- 渲染 ----------
def render(args):
    if not os.path.exists(args.frame):
        raise FileNotFoundError(f'找不到帧图：{args.frame}')
    if not os.path.exists(SONG):
        raise FileNotFoundError('缺少 macOS 宋体 /System/Library/Fonts/Supplemental/Songti.ttc')
    frame = Image.open(args.frame).convert('RGB')
    frame = grade(frame)  # 只做正常全图调色，不做任何美颜

    # 1) 浅薄荷青 → 奶白 → 暖燕麦 连续渐变（取自参考渐变）
    stops_pos = np.array([0.00, 0.18, 0.36, 0.50, 0.64, 0.82, 1.00], dtype=np.float32)
    stops_col = np.array([
        C_MINT,                 # DFEEEB
        (231, 241, 238),        # E7F1EE
        (240, 245, 240),        # F0F5F0
        C_MILK,                 # F7F8F1
        C_CREAM,                # F8F3E9
        (244, 239, 231),        # F4EFE7
        C_OAT,                  # F2EADF
    ], dtype=np.float32) / 255.0
    yfrac = np.clip(Ylog / float(INNER_H), 0, 1)[:, 0]
    rows = np.stack([np.interp(yfrac, stops_pos, stops_col[:, c]) for c in range(3)], axis=-1)  # SH x 3
    bg = np.broadcast_to(rows[:, None, :], (SH, SW, 3)).astype(np.float32).copy()

    def blob_mix(img, color, cx, cy, rx, ry, strength):
        w = np.exp(-(((Xlog - cx) / rx) ** 2 + ((Ylog - cy) / ry) ** 2)) * strength
        return img * (1 - w[..., None]) + color[None, None, :] * w[..., None]

    white = np.array([1.0, 1.0, 1.0], dtype=np.float32)
    # 只加极轻的柔光，不破坏参考图那种干净的纵向渐变
    bg = blob_mix(bg, white, 170, 180, 430, 300, 0.09)
    bg = blob_mix(bg, np.array(C_MINT, dtype=np.float32) / 255.0, 860, 210, 380, 270, 0.07)
    bg = blob_mix(bg, np.array(C_CREAM, dtype=np.float32) / 255.0, 220, 1360, 400, 300, 0.07)
    bg = blob_mix(bg, white, 820, 1420, 320, 230, 0.05)
    poster = Image.fromarray((np.clip(bg, 0, 1) * 255).astype('uint8'), 'RGB')

    # 2) 中间完整画面玻璃卡
    pm_out = rect_mask(PHOTO_OUTER, PHOTO_RADIUS)
    pm_in = rect_mask(PHOTO_INNER, PHOTO_INNER_RADIUS)
    poster = add_shadow(poster, pm_out, offset=(0, 16), blur=25, opacity=0.24)
    poster = frost_panel(poster, pm_out, blur=18, tint=(249, 252, 247), tint_alpha=0.42)
    tw, th = sf(PHOTO_INNER[2] - PHOTO_INNER[0]), sf(PHOTO_INNER[3] - PHOTO_INNER[1])
    photo = make_photo_view(frame, tw, th, sf(14))
    px0, py0 = sf(PHOTO_INNER[0]), sf(PHOTO_INNER[1])
    poster.paste(photo, (px0, py0), pm_in.crop((px0, py0, px0 + tw, py0 + th)))
    poster = glass_finish(poster, pm_out, PHOTO_OUTER, PHOTO_RADIUS,
                          inner_mask=pm_in, inner_box=PHOTO_INNER, inner_radius=PHOTO_INNER_RADIUS,
                          ring_alpha=0.63, reflection=0.72, outer_border_alpha=245, sheen_strength=0.065)

    # 3) 底部金句/公式玻璃卡
    im_out = rect_mask(INFO_OUTER, INFO_RADIUS)
    poster = add_shadow(poster, im_out, offset=(0, 13), blur=23, opacity=0.21)
    poster = frost_panel(poster, im_out, blur=18, tint=(253, 253, 248), tint_alpha=0.45)
    poster = glass_finish(poster, im_out, INFO_OUTER, INFO_RADIUS, inner_mask=None,
                          ring_alpha=0.0, reflection=0.92, outer_border_alpha=232, sheen_strength=0.085)

    # 4) 顶部横向标题
    meta = {}
    if args.kicker.strip():
        lines = split_lines(args.kicker)
        f_kick, sz, d0 = fit_font(lines, 6, 30, 22, 760)
        tl = text_layer(); d = ImageDraw.Draw(tl)
        line_center_draw(d, INNER_W / 2, 62, lines[0], f_kick, (*C_ACCENT, 195))
        poster = composite_with_shadow(poster, tl, blur=1.8, offset=(1, 2), shadow_color=(32, 58, 63, 45), shadow_alpha=0.10)
        meta['kicker_px'] = sz

    head_lines = split_lines(args.headline)
    if not head_lines:
        raise ValueError('--headline 不能为空')
    if len(head_lines) > 2:
        head_lines = [head_lines[0], ''.join(head_lines[1:])]
    if len(head_lines) == 1:
        f_head, sz_head, d0 = fit_font(head_lines, 0, 196, 56, 920)
        head_ys = [190]
        sub_y, sub_cap = 346, 86
    else:
        f_head, sz_head, d0 = fit_font(head_lines, 0, 140, 64, 900)
        head_ys = [156, 278]
        sub_y, sub_cap = 376, 74
    tl = text_layer(); d = ImageDraw.Draw(tl)
    for line, yy in zip(head_lines, head_ys):
        line_center_draw(d, INNER_W / 2, yy, line, f_head, (*C_INK, 255))
    poster = composite_with_shadow(poster, tl, blur=3.2, offset=(2, 3), shadow_color=(32, 58, 63, 85), shadow_alpha=0.20)
    meta['headline_px'] = sz_head

    if args.subhead.strip():
        sub_lines = split_lines(args.subhead)[:1]
        f_sub, sz_sub, d0 = fit_font(sub_lines, 1, sub_cap, 46, 900)
        tl = text_layer(); d = ImageDraw.Draw(tl)
        line_center_draw(d, INNER_W / 2, sub_y, sub_lines[0], f_sub, (*C_ACCENT, 252))
        poster = composite_with_shadow(poster, tl, blur=2.2, offset=(1, 2), shadow_color=(32, 58, 63, 55), shadow_alpha=0.14)
        meta['subhead_px'] = sz_sub

    # 5) 底部信息卡：小标签 + 主金句/公式（关键词高亮）+ 辅助金句
    tl = text_layer(); d = ImageDraw.Draw(tl)
    if args.tag.strip():
        f_tagkick, sz_tagk, d0 = fit_font([args.tag], 6, 30, 22, 800)
        line_center_draw(d, INNER_W / 2, 1194, args.tag, f_tagkick, (*C_INK, 188))
        meta['tag_px'] = sz_tagk

    if args.insight.strip():
        insight = args.insight.strip()
        f_ins, sz_ins, d0 = fit_font([insight], 0, 80, 44, 866)
        fullbb = d.textbbox((0, 0), insight, font=f_ins)
        fy = sf(1272) - (fullbb[1] + fullbb[3]) / 2
        total = d.textlength(insight, font=f_ins)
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
        f_q, sz_q, d0 = fit_font([args.quote], 6, 32, 20, 880)
        line_center_draw(d, INNER_W / 2, 1350, args.quote, f_q, (*C_INK, 198))
        meta['quote_px'] = sz_q
    poster = composite_with_shadow(poster, tl, blur=2.4, offset=(1, 2), shadow_color=(32, 58, 63, 65), shadow_alpha=0.14)

    # 6) 组装 1242x1660 成品：奶油白外框 + 圆角内页 + 柔和悬浮阴影
    out = Image.new('RGB', (CANVAS_W, CANVAS_H), C_CLOUD)
    poster_final = poster.resize((INNER_W, INNER_H), Image.LANCZOS)
    rmask = Image.new('L', (CANVAS_W, CANVAS_H), 0)
    ImageDraw.Draw(rmask).rounded_rectangle((INNER_X, INNER_Y, INNER_X + INNER_W, INNER_Y + INNER_H), radius=28, fill=255)
    sh = Image.new('RGBA', (CANVAS_W, CANVAS_H), (60, 94, 96, 0))
    sh.putalpha(rmask.point(lambda p: int(p * 0.17)))
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    out = Image.alpha_composite(out.convert('RGBA'), sh).convert('RGB')
    out.paste(poster_final, (INNER_X, INNER_Y), rmask.crop((INNER_X, INNER_Y, INNER_X + INNER_W, INNER_Y + INNER_H)))

    base = os.path.splitext(args.out)[0]
    os.makedirs(os.path.dirname(os.path.abspath(base)), exist_ok=True)
    jpg = base + '.jpg'; png = base + '.png'
    out.save(jpg, quality=95, subsampling=0, optimize=True)
    out.save(png, optimize=True)
    if args.thumb:
        out.resize((311, 415), Image.LANCZOS).save(base + '_缩略预览.jpg', quality=92, subsampling=0, optimize=True)
    meta.update({'out_jpg': os.path.abspath(jpg), 'out_png': os.path.abspath(png)})
    print(json.dumps(meta, ensure_ascii=False))

def main():
    ap = argparse.ArgumentParser(description='渲染固定样式的横向标题·完整画面·玻璃质感小红书封面')
    ap.add_argument('--frame', required=True, help='已选好的完整正面帧 PNG/JPG（不抠图）')
    ap.add_argument('--headline', required=True, help='主标题（深墨蓝大字；多行用 | 或换行分隔，最多2行）')
    ap.add_argument('--subhead', default='', help='副标题（深薄荷青横排；留空则不加）')
    ap.add_argument('--kicker', default='', help='左上/顶部小眉题，如「一条视频看懂」（可留空）')
    ap.add_argument('--tag', default='', help='底部信息卡小标签，如「AI 智能体 · HARNESS」')
    ap.add_argument('--insight', default='', help='底部金句/公式主行（可含 highlight 关键词）')
    ap.add_argument('--highlight', default='', help='insight 中要用浅薄荷玻璃胶囊强调的关键词')
    ap.add_argument('--quote', default='', help='底部辅助金句（小字）')
    ap.add_argument('--out', required=True, help='输出文件名（带不带 .jpg 均可；会同时输出 .jpg 和 .png）')
    ap.add_argument('--thumb', action='store_true', help='同时输出 311x415 缩略预览')
    args = ap.parse_args()
    render(args)

if __name__ == '__main__':
    main()
