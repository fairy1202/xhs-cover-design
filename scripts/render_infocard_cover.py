#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
小红书「大标题 + 人物动作 + 动态信息卡」封面渲染器（当前默认方案）

特点：
  - 顶部大标题（两行）：第一行大号强调色；第二行深色，可把 highlight 高亮并画手绘下划线；
  - 人物动作素材为透明抠像，内置三种默认动作 hands_open / chin_a / chin_b，以及栏目专用 ask_up / book_stack；
  - 信息卡数量、位置、大小、内容由 --cards-file 的 JSON 决定（1 张、2 张或更多）；
  - 标题两行自动缩以适配宽度；输出 1242×1660 PNG；
  - 配色可沿用海盐蓝等七套配色（默认都用同一布局；卡片色由配色 token 派生）。

用法：
  python3 scripts/render_infocard_cover.py --style-pack 海盐蓝 \
    --action hands_open --headline "Harness|B端产品经理的新机会" --highlight "新机会" \
    --cards-file assets/cards-examples/hands_open_plan1.json \
    --out "/path/方案1.png"

cards JSON 示例：
[
  {"x":20,"y":556,"w":360,"size":"s","rotate":-3,"blocks":[
      {"type":"badge","text":"H"},
      {"type":"lead","text":"好的 Harness 会"},
      {"type":"big","text":"越做越薄"},
      {"type":"quote","lines":["AI 改变的是执行者，","不变的是怎么管好执行者"]}
  ]},
  {"x":858,"y":556,"w":360,"size":"s","rotate":3,"blocks":[
      {"type":"pill","text":"全是你的老朋友"},
      {"type":"icons","columns":2,"items":[
         {"icon":"shield","label":"权限"},{"icon":"flow","label":"流程"},
         {"icon":"network","label":"集成"},{"icon":"document","label":"审计"}
      ]}
  ]}
]
"""
import argparse
import html
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from string import Template

from PIL import Image
from cover_palettes import STYLE_PACKS, get_theme, hexstr, mix
from series_presets import SERIES_PRESETS

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / 'assets' / 'person-actions'
TEMPLATE = HERE / 'infocard_template.html'
CANVAS_W, CANVAS_H = 1242, 1660

ACTION_PRESETS = {
    'hands_open': {
        'label': '双手摊开（人物居中偏下）',
        'cutout': ASSETS / 'hands_open.png',
        'person_style': 'left:50%; bottom:0; width:950px; height:auto; transform:translateX(-50%);',
    },
    'chin_a': {
        'label': '托腮A（人物右下）',
        'cutout': ASSETS / 'chin_a.png',
        'person_style': 'right:0; bottom:0; height:850px; width:auto;',
    },
    'chin_b': {
        'label': '托腮B（人物右下）',
        'cutout': ASSETS / 'chin_b.png',
        'person_style': 'right:0; bottom:0; height:850px; width:auto;',
    },
    'ask_up': {
        'label': '举手提问（食指向上，人物居中；产品100问专用）',
        'cutout': ASSETS / 'product100_ask.png',
        'person_style': 'left:50%; bottom:0; height:1040px; width:auto; transform:translateX(-50%);',
    },
    'book_stack': {
        'label': '抱书推荐（人物右下；产品书单专用）',
        'cutout': ASSETS / 'productbook_stack.png',
        'person_style': 'right:0; bottom:0; height:960px; width:auto;',
    },
}

# 栏目专用人物动作：不带对应 --series 时直接拒绝，避免混进默认三动作。
RESERVED_ACTIONS = {
    'ask_up': '产品100问',
    'book_stack': '产品书单',
}

ICONS = {
    'shield': '<path d="M32 7 L53 16 V31 C53 44 44 53 32 58 C20 53 11 44 11 31 V16 Z"/><path d="M22 32 L29 39 L43 25"/>',
    'flow': '<rect x="7" y="9" width="21" height="16" rx="4"/><rect x="36" y="39" width="21" height="16" rx="4"/><path d="M28 17 H41 V32 M17 25 V48 H36"/>',
    'network': '<circle cx="32" cy="32" r="8"/><circle cx="11" cy="14" r="5"/><circle cx="53" cy="14" r="5"/><circle cx="11" cy="50" r="5"/><circle cx="53" cy="50" r="5"/><path d="M15 18 L26 26 M49 18 L38 26 M15 46 L26 38 M49 46 L38 38"/>',
    'document': '<path d="M18 8 H39 L52 21 V56 H18 Z"/><path d="M39 8 V21 H52"/><path d="M25 39 L31 45 L42 32"/>',
    'code': '<path d="M23 16 L7 32 L23 48"/><path d="M41 16 L57 32 L41 48"/><path d="M36 10 L28 54"/>',
    'flame': '<path d="M33 7 C37 18 49 24 49 39 C49 51 41 58 32 58 C22 58 14 50 14 39 C14 30 20 25 24 19 C26 24 29 26 31 27 C31 19 32 12 33 7 Z"/><path d="M32 38 C36 43 38 46 36 51 C34 55 30 56 27 53 C24 49 27 43 32 38 Z" fill="currentColor" stroke="none" opacity=".85"/>',
    'layers': '<path d="M32 9 L56 23 L32 37 L8 23 Z"/><path d="M8 34 L32 48 L56 34"/><path d="M8 44 L32 58 L56 44"/>',
    'check': '<circle cx="32" cy="32" r="24"/><path d="M20 33 L28 41 L44 24"/>',
    'spark': '<path d="M32 8 C34 22 40 28 54 32 C40 36 34 42 32 56 C30 42 24 36 10 32 C24 28 30 22 32 8 Z" fill="currentColor" stroke="none"/>',
}

SEA_SALT_BG = (
    "radial-gradient(800px 560px at 84% 2%, rgba(255,255,255,.92) 0%, rgba(255,255,255,0) 66%), "
    "radial-gradient(950px 760px at 6% 99%, rgba(255,246,231,.9) 0%, rgba(255,246,231,0) 70%), "
    "radial-gradient(620px 520px at 16% 22%, rgba(168,195,214,.22) 0%, rgba(168,195,214,0) 70%), "
    "linear-gradient(180deg,#DBEBE7 0%,#E9F2EB 24%,#F7F7F0 49%,#F4EEE2 76%,#EFE4D3 100%)"
)


def _rgba(rgb, alpha):
    return 'rgba(%d, %d, %d, %s)' % (int(rgb[0]), int(rgb[1]), int(rgb[2]), alpha)


def find_chrome():
    env = os.environ.get('CHROME_BIN')
    cands = [env,
             '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
             '/Applications/Chromium.app/Contents/MacOS/Chromium',
             '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge']
    for name in ('google-chrome', 'chromium', 'chromium-browser'):
        cands.append(shutil.which(name))
    for c in cands:
        if c and os.path.exists(c):
            return c
    raise RuntimeError('找不到 Chrome/Chromium；请设置 CHROME_BIN')


def esc(text):
    return html.escape(str(text or ''), quote=False)


def background_css(pack, theme):
    if pack == '海盐蓝':
        return SEA_SALT_BG
    stops = theme['stops']
    pos = [0, 18, 36, 50, 64, 82, 100]
    linear = ', '.join('%s %d%%' % (hexstr(stops[i]), pos[i]) for i in range(7))
    glow = mix(theme['mid'], theme['bottom'], 0.40)
    return (
        "radial-gradient(800px 560px at 84% 2%, rgba(255,255,255,.86) 0%, rgba(255,255,255,0) 66%), "
        f"radial-gradient(950px 760px at 6% 99%, {_rgba(glow, .82)} 0%, {_rgba(glow, 0)} 70%), "
        f"linear-gradient(180deg, {linear})"
    )


def color_vars(pack, theme):
    ink, accent = theme['ink'], theme['accent']
    glass = theme['glass']
    if pack == '海盐蓝':
        badge = ('#458F93', '#2F6C72', '#1E4E55')
        pill = ('#3B878B', '#2F6C72', '#235A61')
        card_top, card_mid, card_bottom = 'rgba(255,255,255,.95)', 'rgba(250,248,240,.93)', 'rgba(233,242,236,.93)'
    else:
        deep = mix(accent, (0, 0, 0), 0.28)
        high = mix(accent, (255, 255, 255), 0.18)
        badge = (hexstr(high), hexstr(accent), hexstr(deep))
        pill = (hexstr(high), hexstr(accent), hexstr(deep))
        card_top = 'rgba(255,255,255,.95)'
        card_mid = _rgba(theme['mid'], .93)
        card_bottom = _rgba(glass, .93)
    return {
        'ink': hexstr(ink), 'accent': hexstr(accent),
        'ink_rgb': '%d, %d, %d' % tuple(ink),
        'accent_rgb': '%d, %d, %d' % tuple(accent),
        'glass_rgb': '%d, %d, %d' % tuple(glass),
        'badge_a': badge[0], 'badge_b': badge[1], 'badge_c': badge[2],
        'pill_a': pill[0], 'pill_b': pill[1], 'pill_c': pill[2],
        'card_top': card_top, 'card_mid': card_mid, 'card_bottom': card_bottom,
        'bg_css': background_css(pack, theme),
    }


def icon_svg(name):
    if name not in ICONS:
        raise ValueError('未知图标：%s；可用：%s' % (name, ', '.join(sorted(ICONS))))
    return ('<svg viewBox="0 0 64 64" fill="none" stroke="currentColor" stroke-width="4.8" '
            'stroke-linecap="round" stroke-linejoin="round">%s</svg>') % ICONS[name]


def build_title(headline, highlight):
    lines = [x.strip() for x in str(headline or '').split('|') if x.strip()]
    if not lines:
        raise ValueError('--headline 不能为空；两行用 | 分隔，例如 Harness|B端产品经理的新机会')
    if len(lines) > 2:
        raise ValueError('--headline 最多两行（用 | 分隔）')
    parts = ['<div class="title">']
    parts.append('<div class="l1"><span class="l1-fit">%s</span></div>' % esc(lines[0]))
    if len(lines) == 2:
        second = lines[1]
        content = esc(second)
        hl = (highlight or '').strip()
        if hl:
            if hl not in second:
                raise ValueError('--highlight 必须原样出现在标题第二行中：%r' % hl)
            i = second.index(hl)
            pre, mid, post = second[:i], hl, second[i + len(hl):]
            underline = ('<svg viewBox="0 0 360 24" aria-hidden="true"><path d="M5 13 C70 4, 140 20, 212 11 '
                         'C268 4, 320 8, 355 15" fill="none" stroke="currentColor" stroke-width="8" '
                         'stroke-linecap="round" opacity=".72"/></svg>')
            content = '%s<span class="acc">%s%s</span>%s' % (esc(pre), esc(mid), underline, esc(post))
        elif highlight:
            raise ValueError('只有一行标题时无法标注第二行 highlight')
        parts.append('<div class="l2"><span class="l2-fit">%s</span></div>' % content)
    elif (highlight or '').strip():
        raise ValueError('只有一行标题时无法标注第二行 highlight')
    parts.append('</div>')
    return '\n  '.join(parts), lines


def build_card(card, idx, y_offset=0):
    if 'blocks' not in card or not isinstance(card['blocks'], list):
        raise ValueError('card #%d 缺少 blocks 数组' % (idx + 1))
    size = card.get('size', 'm')
    if size not in ('s', 'm', 'l'):
        raise ValueError('card #%d 的 size 只能是 s / m / l' % (idx + 1))
    x, y, w = card.get('x'), card.get('y'), card.get('w')
    if None in (x, y, w):
        raise ValueError('card #%d 需要 x / y / w' % (idx + 1))
    rot = float(card.get('rotate', 0))
    html_blocks = []
    for b in card['blocks']:
        t = b.get('type')
        if t == 'badge':
            html_blocks.append('<div class="badge">%s</div>' % esc(b.get('text')))
        elif t == 'lead':
            html_blocks.append('<div class="lead">%s</div>' % esc(b.get('text')))
        elif t == 'big':
            html_blocks.append('<div class="big">%s</div>' % esc(b.get('text')))
        elif t == 'quote':
            lines = b.get('lines') or str(b.get('text', '')).split('|')
            if isinstance(lines, str):
                lines = lines.split('|')
            html_blocks.append('<div class="quote">%s</div>' % ''.join('<div>%s</div>' % esc(l) for l in lines if str(l).strip()))
        elif t == 'pill':
            html_blocks.append('<div class="pill">%s</div>' % esc(b.get('text')))
        elif t == 'icons':
            items = b.get('items') or []
            cols = int(b.get('columns', 2))
            if cols < 1 or cols > 4:
                raise ValueError('icons.columns 必须是 1–4')
            cells = []
            for it in items:
                cells.append('<div class="item"><div class="ico">%s</div><div class="lbl">%s</div></div>'
                             % (icon_svg(it.get('icon', 'spark')), esc(it.get('label'))))
            html_blocks.append('<div class="icons cols-%d">%s</div>' % (cols, ''.join(cells)))
        else:
            raise ValueError('未知 block type：%r（支持 badge / lead / big / quote / pill / icons）' % t)
    style = ('left:%spx; top:%spx; width:%spx; transform:rotate(%sdeg); transform-origin:50%% 50%%;'
             % (x, y + y_offset, w, rot))
    return '<div class="card size-%s" style="%s">%s</div>' % (size, style, '\n    '.join(html_blocks))


def load_cards(path):
    data = json.load(open(path, encoding='utf-8'))
    if isinstance(data, dict) and 'cards' in data:
        data = data['cards']
    if not isinstance(data, list) or not data:
        raise ValueError('cards 文件必须是非空数组，或包含 cards 数组的对象')
    return data


def render(args):
    series = SERIES_PRESETS.get(args.series) if args.series else None
    if series:
        action_id = args.action or series.get('action')
        if not action_id:
            raise ValueError('栏目「%s」沿用默认三动作，请用 --action 指定 hands_open / chin_a / chin_b'
                             % series['label'])
        allowed_actions = series.get('actions') or [series.get('action')]
        if action_id not in allowed_actions:
            if len(allowed_actions) == 1:
                raise ValueError('栏目「%s」固定使用人物动作 %s，不能改用 %s'
                                 % (series['label'], allowed_actions[0], action_id))
            raise ValueError('栏目「%s」沿用默认三动作，只能使用 %s，不能使用 %s'
                             % (series['label'], ' / '.join(allowed_actions), action_id))
        if series.get('lock_person', True):
            if args.cutout:
                raise ValueError('栏目「%s」的人物抠像已固定，不能使用 --cutout 覆盖' % series['label'])
            if args.person_style:
                raise ValueError('栏目「%s」的人物站位已固定，不能使用 --person-style 覆盖' % series['label'])
        style_pack = args.style_pack or series.get('style_pack')
    else:
        action_id = args.action
        if not action_id:
            raise ValueError('需要 --action（默认三动作）或 --series（栏目专用动作）')
        if action_id in RESERVED_ACTIONS:
            raise ValueError('%s 是栏目「%s」的固定人物，请加 --series %s'
                             % (action_id, RESERVED_ACTIONS[action_id], RESERVED_ACTIONS[action_id]))
        if not args.style_pack:
            raise ValueError('非栏目封面需要 --style-pack，沿用剪辑阶段确认的配色')
        style_pack = args.style_pack

    theme = get_theme(style_pack)
    colors = color_vars(style_pack, theme)
    title_html, headline_lines = build_title(args.headline, args.highlight)
    cards = load_cards(args.cards_file) if args.cards_file else []
    if series:
        required_cards = series.get('card_count', None)
        if required_cards == 0 and args.cards_file:
            raise ValueError('栏目「%s」不使用信息卡片，请不要传 --cards-file' % series['label'])
        if required_cards == 0 and cards:
            raise ValueError('栏目「%s」固定不使用信息卡片（0 张），不需要 cards JSON' % series['label'])
        if required_cards is not None and required_cards > 0 and len(cards) != required_cards:
            raise ValueError('栏目「%s」固定只使用 %d 张卡片' % (series['label'], required_cards))
        if required_cards is None and not cards:
            raise ValueError('栏目「%s」沿用原来的信息卡样式，需要 --cards-file' % series['label'])
    elif not cards:
        raise ValueError('非栏目封面需要 --cards-file（动态信息卡）')
    card_y_offset = series.get('card_y_offset', 0) if series else 0
    cards_html = '\n  '.join(build_card(c, i, card_y_offset) for i, c in enumerate(cards))

    # 栏目附加展示位：目前只有「产品书单」的书封面位。
    extra_html = ''
    book_cover_out = []
    if series and series.get('book_slot_html'):
        covers = args.book_cover or []
        slot_count = series.get('book_slot_count', 1)
        if len(covers) > slot_count:
            raise ValueError('栏目「%s」只有 %d 个书封展示位，传入的书封图片过多'
                             % (series['label'], slot_count))
        if args.book_cover:
            slots = []
            for i in range(slot_count):
                label = '书封面展示位 %d' % (i + 1)
                if i < len(covers):
                    book_path = Path(covers[i]).resolve()
                    if not book_path.exists():
                        raise FileNotFoundError('找不到书封面图片：' + str(book_path))
                    slot = ('<div class="book-slot" role="img" aria-label="%s">'
                            '<img src="%s" alt="书封面 %d"></div>'
                            % (label, book_path.as_uri(), i + 1))
                    book_cover_out.append(str(book_path))
                else:
                    slot = ('<div class="book-slot" role="img" aria-label="%s">%s</div>'
                            % (label, series.get('book_placeholder_html', '')))
                slots.append(slot)
            extra_html = ('<div class="book-stack" role="img" aria-label="书封面展示区（上下两张）">'
                          + ''.join(slots) + '</div>')
        else:
            extra_html = series['book_slot_html']
    elif args.book_cover:
        raise ValueError('只有栏目「产品书单」支持 --book-cover')

    preset = ACTION_PRESETS[action_id]
    cutout = Path(args.cutout).resolve() if args.cutout else preset['cutout'].resolve()
    if not cutout.exists():
        raise FileNotFoundError('找不到人物抠像：' + str(cutout))
    person_style = args.person_style or preset['person_style']
    page = Template(TEMPLATE.read_text(encoding='utf-8')).substitute(
        title_html=title_html, cards_html=cards_html,
        person_src=cutout.as_uri(), person_style=person_style,
        series_html=series['masthead_html'] if series else '',
        series_css=series['css'] if series else '',
        stage_class=series['stage_class'] if series else '',
        series_extra_html=extra_html,
        spark_shift_y='%dpx' % args.spark_shift_y,
        **colors)

    out = args.out
    if not out.lower().endswith('.png'):
        out += '.png'
    out_png = os.path.abspath(out)
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    tmp = tempfile.mkdtemp(prefix='xhs-infocard-')
    html_path = os.path.join(tmp, 'cover.html')
    open(html_path, 'w', encoding='utf-8').write(page)
    chrome = find_chrome()
    profile = tempfile.mkdtemp(prefix='xhs-infocard-chrome-')
    try:
        cmd = [chrome, '--headless=new', '--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage',
               '--hide-scrollbars', '--no-first-run', '--no-default-browser-check',
               '--user-data-dir=' + profile, '--force-device-scale-factor=1',
               '--window-size=%d,%d' % (CANVAS_W, CANVAS_H), '--virtual-time-budget=3500',
               '--screenshot=' + out_png, Path(html_path).as_uri()]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if proc.returncode != 0 or not os.path.exists(out_png):
            tail = (proc.stderr or proc.stdout or '').strip().splitlines()[-6:]
            raise RuntimeError('Chrome 渲染失败：' + ' | '.join(tail))
    finally:
        shutil.rmtree(profile, ignore_errors=True)
        shutil.rmtree(tmp, ignore_errors=True)
    with Image.open(out_png) as im:
        if im.size != (CANVAS_W, CANVAS_H):
            raise RuntimeError('输出尺寸应为 1242×1660，实际 %s' % (im.size,))
    meta = {'style_pack': style_pack, 'action': action_id, 'action_label': preset['label'],
            'series': series['label'] if series else '',
            'column_tag': series['label'] if series else '',
            'out_png': out_png, 'size': [CANVAS_W, CANVAS_H], 'headline_lines': headline_lines,
            'highlight': args.highlight or '', 'card_count': len(cards),
            'book_cover': book_cover_out, 'cutout': str(cutout),
            'spark_shift_y': args.spark_shift_y}
    print(json.dumps(meta, ensure_ascii=False))
    return meta


def main():
    ap = argparse.ArgumentParser(description='渲染「大标题 + 人物动作 + 动态信息卡」小红书封面')
    ap.add_argument('--style-pack', default=None, choices=STYLE_PACKS,
                    help='配色包；默认沿用剪辑确认的那套；栏目未指定时用栏目默认色')
    ap.add_argument('--series', default=None, choices=list(SERIES_PRESETS),
                    help='栏目：产品100问（固定栏目名+人物抠像+站位，只出 1 张）')
    ap.add_argument('--action', default=None, choices=list(ACTION_PRESETS),
                    help='人物动作；栏目封面可省略（产品100问 ask_up / 产品书单 book_stack）')
    ap.add_argument('--headline', required=True,
                    help='大标题；用 | 分两行：第一行大号强调色，第二行深色可高亮；产品书单传本期关键词')
    ap.add_argument('--highlight', default='', help='可选：第二行里要高亮并画手绘下划线的词（原样出现）')
    ap.add_argument('--cards-file', default=None,
                    help='信息卡 JSON 文件；栏目「产品100问」「产品书单」不使用卡片，不要传')
    ap.add_argument('--book-cover', action='append', default=None,
                    help='可选：书封面图片路径（仅产品书单，最多 2 张，可重复传两次）；不传则渲染上下两个书封面展示位占位')
    ap.add_argument('--out', required=True, help='输出 PNG 路径')
    ap.add_argument('--cutout', default=None, help='可选：覆盖内置动作的透明人物 PNG')
    ap.add_argument('--person-style', default=None, help='可选：覆盖人物 CSS 定位（如 left:50%;bottom:0;width:950px;transform:translateX(-50%);）')
    ap.add_argument('--spark-shift-y', type=int, default=0,
                    help='可选：整体上下平移三枚星芒装饰（px）；三图标三卡布局用 -89，默认 0 不改变其他版式')
    args = ap.parse_args()
    try:
        render(args)
    except ValueError as exc:
        ap.error(str(exc))


if __name__ == '__main__':
    main()
