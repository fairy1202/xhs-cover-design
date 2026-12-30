#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""默认一次渲染四张同色、同帧、同文案的小红书封面，只变底部信息区。

默认四张：
  A  原版卡片（磨砂玻璃卡里的三行居中信息）
  B  无框居中（短横线 + 三段文字直接落在渐变上）
  C  无框左对齐（左侧强调色竖线 + 三段左对齐文字）
  D  大字关键词（去掉卡片，把 highlight 关键词放大成第二视觉重心）

四张共用：同一配色、同一帧、同一标题/金句、同一顶部居中排版、同一外框。
如需之前的“顶部标题三版式”，显式传 `--set title`。
"""
import argparse
import json
import os
import re
import subprocess
import sys
from argparse import Namespace

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import render_cover as rc
from cover_palettes import STYLE_PACKS

DEFAULT_BOTTOM_JOBS = [
    ('classic', '封面A_原版卡片', 'A｜原版卡片'),
    ('bare', '封面B_无框居中', 'B｜无框居中'),
    ('bareleft', '封面C_无框左对齐', 'C｜无框左对齐'),
    ('hero', '封面D_大字关键词', 'D｜大字关键词'),
]


def _normalize_title(s):
    return re.sub(r'[\s|｜]+', '', s or '')


def _hero_ready(insight, highlight):
    insight = (insight or '').strip()
    highlight = (highlight or '').strip()
    return bool(insight and highlight and highlight in insight and insight.endswith(highlight))


def main():
    ap = argparse.ArgumentParser(description='默认渲染四张同风格封面（只变底部信息区）+ 四选一对比图')
    ap.add_argument('--style-pack', required=True, choices=STYLE_PACKS,
                    help='配色包：海盐蓝 / 雾玫粉 / 杏桃香槟 / 薰衣月砂 / 森雾亚麻 / 晴空柔黄 / 竹月茶金')
    ap.add_argument('--set', dest='set_mode', choices=('bottom', 'title'), default='bottom',
                    help='默认 bottom=四种底部形式；title=可选的顶部 A/B/C 三版式（仅文字排版）')
    ap.add_argument('--frame', required=True, help='唯一使用的完整人物帧（四张都用这一帧）')
    ap.add_argument('--kicker', default='', help='顶部小眉题')
    ap.add_argument('--headline', required=True, help='主标题；四张用同一段文字')
    ap.add_argument('--stack-headline', default='',
                    help='仅 title 模式可选：C 版的语义断行，用 | 标出断点；去掉空格和 | 后必须与 --headline 完全一致')
    ap.add_argument('--subhead', default='', help='副标题')
    ap.add_argument('--tag', default='', help='底部信息区小标签')
    ap.add_argument('--insight', default='', help='底部主金句/公式')
    ap.add_argument('--highlight', default='', help='insight 里要强调的关键词；大字关键词版要求它出现在 insight 末尾')
    ap.add_argument('--quote', default='', help='底部辅助金句')
    ap.add_argument('--outdir', required=True, help='输出目录；会自动创建')
    args = ap.parse_args()

    os.makedirs(args.outdir, exist_ok=True)
    common = dict(
        style_pack=args.style_pack,
        frame=args.frame,
        kicker=args.kicker,
        subhead=args.subhead,
        tag=args.tag,
        insight=args.insight,
        highlight=args.highlight,
        quote=args.quote,
        thumb=False,
    )

    jobs = []
    if args.set_mode == 'bottom':
        if args.stack_headline.strip():
            raise SystemExit('--stack-headline 只用于 --set title 的顶部双行版')
        if not _hero_ready(args.insight, args.highlight):
            raise SystemExit('默认四方案里的「大字关键词」需要 highlight 出现在 insight 末尾且两者都非空；请调整文案后再渲染，或显式使用 --set title')
        for bottom, base, label in DEFAULT_BOTTOM_JOBS:
            jobs.append(dict(layout='center', bottom_style=bottom, headline=args.headline,
                             base=base, label=label))
        set_title = '封面四选一 · ' + args.style_pack
        set_note = '同配色 · 同画面 · 同文案，仅底部信息区形式不同'
        comparison_name = '封面四选一对比.jpg'
    else:
        c_headline = args.headline
        if args.stack_headline.strip():
            if _normalize_title(args.stack_headline) != _normalize_title(args.headline):
                raise SystemExit('--stack-headline 在去掉空格与 | 后必须与 --headline 完全一致')
            if '|' not in args.stack_headline and '\n' not in args.stack_headline:
                raise SystemExit('--stack-headline 需要用 | 标出断点')
            c_headline = args.stack_headline
        jobs = [
            dict(layout='center', bottom_style='classic', headline=args.headline, base='封面A_居中版'),
            dict(layout='left', bottom_style='classic', headline=args.headline, base='封面B_左对齐版'),
            dict(layout='stack', bottom_style='classic', headline=c_headline, base='封面C_双行标题版'),
        ]
        c_resolved = rc.resolve_layout('stack', c_headline)
        if c_resolved['layout_effective'] != 'stack':
            jobs[2]['base'] = '封面C_右对齐版'
        set_title = '封面三选一 · ' + args.style_pack
        set_note = '同配色 · 同画面 · 同文案，仅顶部文字排版不同'
        comparison_name = '封面三选一对比.jpg'

    metas = []
    labels = []
    for job in jobs:
        ns = Namespace(layout=job['layout'], bottom_style=job['bottom_style'],
                       headline=job['headline'], out=os.path.join(args.outdir, job['base']), **common)
        meta = rc.render(ns)
        metas.append(meta)
        if 'label' in job:
            labels.append(job['label'])
        else:
            labels.append('%s｜%s' % (job['base'][2], rc.LAYOUT_LABELS[meta['layout_effective']]))

    compare = os.path.join(HERE, 'compare_covers.py')
    cmd = [
        sys.executable, compare,
        '--inputs', *[m['out_jpg'] for m in metas],
        '--labels', *labels,
        '--title', set_title,
        '--note', set_note,
        '--out', os.path.join(args.outdir, comparison_name),
    ]
    subprocess.run(cmd, check=True)
    print(json.dumps({
        'style_pack': args.style_pack,
        'set': args.set_mode,
        'labels': labels,
        'outdir': os.path.abspath(args.outdir),
        'comparison': os.path.abspath(os.path.join(args.outdir, comparison_name)),
        'same_frame': True,
        'same_copy': True,
    }, ensure_ascii=False))


if __name__ == '__main__':
    main()
