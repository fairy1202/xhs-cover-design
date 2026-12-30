#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
小红书封面渲染器 · 已锁定方案「上下双标题区 × 中部人像破框」（居中对称 A 版）

版式（锁定，3:4 画布 1242×1660）：
  顶部 0–600    标题渐变背景区：居中主标题（1–2 行）+ 强调色副标题；
                默认不加「一条视频看懂」这类小眉题。
  中部 600–1130 视频画面带：完整 16:9 帧居中，边缘无缝延展；约占 32%。
  人物          从画面里向上破框 ~180px，居中站在视频带底边，透明抠像 + 柔和投影。
  底部 1130–1660 标题渐变背景区：短横线 + 标签 + 核心结论（关键词玻璃胶囊）+ 辅助金句。

七套配色包共用同一版式：海盐蓝 / 雾玫粉 / 杏桃香槟 / 薰衣月砂 / 森雾亚麻 / 晴空柔黄 / 竹月茶金。
只替换色板，不改变结构、字体、字号上限与组件几何。

渲染链路：Python（选色/拼模板/调 Chrome）→ popout_assets.py（Vision 抠像 + 视频带）→
          Chrome headless 截图输出 1242×1660 PNG。

用法：
  python3 render_cover.py --style-pack 海盐蓝 \
    --frame "/path/frame_18s.png" \
    --headline "Harness|B端产品经理的新机会" \
    --subhead "权限、流程、集成、审计，全是你的老朋友" \
    --tag "B端产品经理 · HARNESS" \
    --insight "好的 Harness 会越做越薄" --highlight "越做越薄" \
    --quote "AI 改变的是执行者，不变的是怎么管好执行者" \
    --out "/path/最终封面.png"
"""
import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path
from string import Template

from PIL import Image

from cover_palettes import STYLE_PACKS, get_theme, hexstr, mix
import popout_assets

CANVAS_W, CANVAS_H = 1242, 1660
BAND_TOP, BAND_BOTTOM = 600, 1130
PERSON_HEIGHT = 714          # 人物可见高度（从头顶到视频带底边）
PERSON_CENTER_X = 621
MAX_PERSON_WIDTH = 1040

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_PATH = os.path.join(HERE, 'popout_template.html')

SEA_SALT_BG = (
    "radial-gradient(820px 600px at 84% 3%, rgba(255,255,255,.88) 0%, rgba(255,255,255,0) 66%), "
    "radial-gradient(940px 760px at 8% 97%, rgba(255,247,234,.92) 0%, rgba(255,247,234,0) 70%), "
    "linear-gradient(180deg, #DBEBE7 0%, #E8F2EB 22%, #F6F7F0 47%, #F5F0E5 72%, #F0E6D6 100%)"
)


def _rgba(rgb, alpha):
    return 'rgba(%d, %d, %d, %s)' % (int(rgb[0]), int(rgb[1]), int(rgb[2]), alpha)


def find_chrome():
    env = os.environ.get('CHROME_BIN')
    candidates = [
        env,
        '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
        '/Applications/Chromium.app/Contents/MacOS/Chromium',
        '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
        '/Applications/Brave Browser.app/Contents/MacOS/Brave Browser',
    ]
    for name in ('google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser'):
        candidates.append(shutil.which(name))
    for c in candidates:
        if c and os.path.exists(c):
            return c
    raise RuntimeError('找不到 Chrome/Chromium；请安装 Google Chrome 或设置环境变量 CHROME_BIN')


def background_css(pack, theme):
    """七套配色共用的满版渐变结构；海盐蓝沿用已确认封面的精确色值。"""
    if pack == '海盐蓝':
        return SEA_SALT_BG
    stops = theme['stops']
    pos = [0, 18, 36, 50, 64, 82, 100]
    linear = ', '.join('%s %d%%' % (hexstr(stops[i]), pos[i]) for i in range(len(stops)))
    glow = mix(theme['mid'], theme['bottom'], 0.40)
    return (
        "radial-gradient(820px 600px at 84% 3%, rgba(255,255,255,.82) 0%, rgba(255,255,255,0) 66%), "
        f"radial-gradient(940px 760px at 8% 97%, {_rgba(glow, .78)} 0%, {_rgba(glow, 0)} 70%), "
        f"linear-gradient(180deg, {linear})"
    )


def theme_css(pack, theme):
    ink, accent, glass = theme['ink'], theme['accent'], theme['glass']
    if pack == '海盐蓝':
        pill_top, pill_bottom = 'rgba(217,235,230,.95)', 'rgba(198,224,218,.78)'
    else:
        pill_top, pill_bottom = _rgba(mix(glass, (255, 255, 255), 0.32), .95), _rgba(glass, .80)
    return {
        'ink': hexstr(ink),
        'accent': hexstr(accent),
        'ink_rgb': '%d, %d, %d' % tuple(ink),
        'accent_rgb': '%d, %d, %d' % tuple(accent),
        'shadow_rgb': '%d, %d, %d' % tuple(ink),
        'pill_top': pill_top,
        'pill_bottom': pill_bottom,
        'bg_css': background_css(pack, theme),
    }


def split_headline(text):
    lines = [x.strip() for x in re.split(r'[|\n]', text or '') if x.strip()]
    if not lines:
        raise ValueError('--headline 不能为空；两行标题用 | 断行，例如 "Harness|B端产品经理的新机会"')
    if len(lines) > 2:
        raise ValueError('--headline 最多两行（用 | 断行）')
    return lines


def esc(text):
    return html.escape(text or '', quote=False)


def make_headline_html(lines):
    if len(lines) == 1:
        return '<div class="headline"><span class="l1"><span class="fit">%s</span></span></div>' % esc(lines[0])
    first_is_ascii = all(ord(c) < 128 for c in lines[0])
    cls = '' if first_is_ascii else ' same'
    return (
        '<div class="headline">'
        '<span class="l1%s"><span class="fit">%s</span></span>'
        '<span class="l2"><span class="fit">%s</span></span>'
        '</div>'
    ) % (cls, esc(lines[0]), esc(lines[1]))


def make_bottom_html(tag, insight, highlight, quote):
    parts = ['<div class="bline"></div>']
    classes = []
    if (tag or '').strip():
        parts.append('<div class="btag"><span class="fit">%s</span></div>' % esc(tag.strip()))
    else:
        classes.append('no-tag')
    insight = (insight or '').strip()
    highlight = (highlight or '').strip()
    if insight:
        if highlight:
            if highlight not in insight:
                raise ValueError('--highlight 必须原样出现在 --insight 中：%r' % highlight)
            i = insight.index(highlight)
            line = esc(insight[:i]) + '<span class="pill">%s</span>' % esc(highlight) + esc(insight[i + len(highlight):])
        else:
            line = esc(insight)
        parts.append('<div class="bin"><span class="fitline">%s</span></div>' % line)
    if (quote or '').strip():
        parts.append('<div class="bq"><span class="fit">%s</span></div>' % esc(quote.strip()))
    else:
        classes.append('no-quote')
    return '\n    '.join(parts), ' '.join(classes)


def person_geometry(cutout_size):
    cw, ch = cutout_size
    height = float(PERSON_HEIGHT)
    width = height * cw / ch
    if width > MAX_PERSON_WIDTH:
        width = float(MAX_PERSON_WIDTH)
        height = width * ch / cw
    left = round(PERSON_CENTER_X - width / 2.0, 2)
    top = round(BAND_BOTTOM - height, 2)
    return left, top, round(width, 2)


def render(args):
    if not os.path.exists(TEMPLATE_PATH):
        raise FileNotFoundError('缺少模板：' + TEMPLATE_PATH)
    frame_path = os.path.abspath(args.frame)
    assets = popout_assets.ensure_assets(frame_path, workdir=getattr(args, 'workdir', None),
                                        cutout=getattr(args, 'cutout', None))
    theme = get_theme(args.style_pack)
    colors = theme_css(args.style_pack, theme)
    lines = split_headline(args.headline)

    if len(lines) == 1:
        mode_class = 'single'
    else:
        mode_class = 'two'

    headline_html = make_headline_html(lines)
    sub_html = ''
    if (args.subhead or '').strip():
        sub_html = '<div class="sub"><span class="fit">%s</span></div>' % esc(args.subhead.strip())
    bottom_html, bottom_class = make_bottom_html(args.tag, args.insight, args.highlight, args.quote)

    left, top, width = person_geometry(assets['cutout_size'])
    band_uri = Path(assets['band']).as_uri()
    cutout_uri = Path(assets['cutout']).as_uri()

    override_size = getattr(args, 'subhead_size', None)
    sub_single = override_size if override_size else 54
    sub_two = override_size if override_size else 46
    sub_weight = getattr(args, 'subhead_weight', None) or 700

    template = Template(open(TEMPLATE_PATH, encoding='utf-8').read())
    page = template.substitute(
        mode_class=mode_class, bottom_class=bottom_class,
        headline_html=headline_html, sub_html=sub_html, bottom_html=bottom_html,
        band_uri=band_uri, cutout_uri=cutout_uri,
        person_left=left, person_top=top, person_width=width,
        sub_size_single=sub_single, sub_size_two=sub_two, sub_weight=sub_weight,
        title_fill='1' if getattr(args, 'title_fill', False) else '0',
        title_bottom=round(top - 32.0, 2), title_maxw=1180,
        **colors
    )

    out = args.out
    if out.lower().endswith(('.jpg', '.jpeg')):
        out = os.path.splitext(out)[0] + '.png'
    elif not out.lower().endswith('.png'):
        out += '.png'
    out_png = os.path.abspath(out)
    os.makedirs(os.path.dirname(out_png), exist_ok=True)

    html_path = os.path.join(assets['workdir'], 'cover_%s_%s.html' % (args.style_pack, uuid.uuid4().hex[:8]))
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(page)

    chrome = find_chrome()
    profile = tempfile.mkdtemp(prefix='xhs-cover-chrome-')
    try:
        cmd = [
            chrome, '--headless=new', '--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage',
            '--hide-scrollbars', '--no-first-run', '--no-default-browser-check',
            '--user-data-dir=' + profile, '--force-device-scale-factor=1',
            '--window-size=%d,%d' % (CANVAS_W, CANVAS_H), '--virtual-time-budget=3500',
            '--screenshot=' + out_png, Path(html_path).as_uri(),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if proc.returncode != 0 or not os.path.exists(out_png):
            tail = (proc.stderr or proc.stdout or '').strip().splitlines()[-6:]
            raise RuntimeError('Chrome 渲染失败：' + ' | '.join(tail))
    finally:
        shutil.rmtree(profile, ignore_errors=True)

    with Image.open(out_png) as im:
        if im.size != (CANVAS_W, CANVAS_H):
            raise RuntimeError('输出尺寸应为 1242×1660，实际为 %s' % (im.size,))
        size = list(im.size)

    meta = {
        'style_pack': args.style_pack,
        'scheme': 'popout_A_center',
        'scheme_label': '上下双标题区 × 中部人像破框（居中对称）',
        'out_png': out_png,
        'size': size,
        'headline_lines': lines,
        'subhead_px': sub_single if sub_html else None,
        'subhead_weight': sub_weight if sub_html else None,
        'title_fill': bool(getattr(args, 'title_fill', False)),
        'highlight_applied': bool((args.highlight or '').strip()),
        'kicker': None,
        'assets': assets,
        'colors': {
            'top': hexstr(theme['top']), 'mid': hexstr(theme['mid']), 'bottom': hexstr(theme['bottom']),
            'ink': hexstr(theme['ink']), 'accent': hexstr(theme['accent']), 'glass': hexstr(theme['glass']),
        },
    }
    print(json.dumps(meta, ensure_ascii=False))
    return meta


def main():
    ap = argparse.ArgumentParser(
        description='渲染已锁定的「上下双标题区 × 中部人像破框」小红书封面（七套配色共用同一版式）')
    ap.add_argument('--style-pack', required=True, choices=STYLE_PACKS,
                    help='配色包：海盐蓝 / 雾玫粉 / 杏桃香槟 / 薰衣月砂 / 森雾亚麻 / 晴空柔黄 / 竹月茶金')
    ap.add_argument('--frame', required=True, help='已选好的完整正面帧 PNG/JPG（16:9 最佳）；人物会自动抠像破框')
    ap.add_argument('--headline', required=True, help='主标题；用 | 显式断成两行，如 "Harness|B端产品经理的新机会"')
    ap.add_argument('--subhead', default='', help='强调色副标题（横向一行；可留空）')
    ap.add_argument('--subhead-size', type=int, default=None,
                    help='可选：副标题字号上限（px），默认单行 54 / 两行标题 46；用户要求重点突出时可调大，如 88')
    ap.add_argument('--subhead-weight', type=int, default=None, choices=(400, 700, 900),
                    help='可选：副标题字重，默认 700；强调时可传 900')
    ap.add_argument('--title-fill', action='store_true',
                    help='可选：标题自适应顶部背景可用区域（宽度≤1180，底部不碰人物头顶），按可用面积放大占满')
    ap.add_argument('--tag', default='', help='底部小标签，如「B端产品经理 · HARNESS」')
    ap.add_argument('--insight', default='', help='底部核心结论/金句（可含 highlight 关键词）')
    ap.add_argument('--highlight', default='', help='insight 里要用玻璃胶囊强调的关键词（必须原样出现）')
    ap.add_argument('--quote', default='', help='底部辅助金句（小字）')
    ap.add_argument('--out', required=True, help='输出 PNG 路径（带不带 .png 均可）')
    ap.add_argument('--workdir', default=None, help='可选素材缓存目录；默认放在系统临时目录，随帧图指纹失效')
    ap.add_argument('--cutout', default=None, help='可选：已有透明底人像 PNG；不传则自动用 macOS Vision 抠像')
    args = ap.parse_args()
    render(args)


if __name__ == '__main__':
    main()
