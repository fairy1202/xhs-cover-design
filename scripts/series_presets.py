#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""栏目级封面预设。

栏目预设负责三件「不随每期内容变化」的事：
  1. 固定栏目名（文案不可被当期命令行覆盖）；
  2. 固定人物抠像（该栏目只用自己的登记动作）；
  3. 固定栏目名的样式、位置，以及与之配套的标题/人物默认排布。

每期的大标题、高亮词与信息卡文字仍由当期的封面文字方案决定。
"""

# 栏目名里「100」用无衬线粗体单独强调，两侧中文保持宋体 Black。
PRODUCT100_MASTHEAD = (
    '<div class="series-tag" role="img" aria-label="固定栏目：产品100问">'
    '<svg class="tag-bulb" viewBox="0 0 48 48" fill="none" stroke="currentColor" '
    'stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M24 7 C15.7 7 9 13.7 9 22 C9 27.4 11.7 31.3 15.6 34.8 '
    'C17 36 17.5 37.4 17.5 39 H30.5 C30.5 37.4 31 36 32.4 34.8 '
    'C36.3 31.3 39 27.4 39 22 C39 13.7 32.3 7 24 7 Z"/>'
    '<path d="M18.5 43 H29.5 M20.5 47 H27.5"/>'
    '<path d="M24 1 V3.5 M6.5 5 L8.5 7 M41.5 5 L39.5 7 M2.5 21 H5 M43 21 H45.5"/>'
    '</svg>'
    '<span class="tag-name">产品</span><span class="tag-num">100</span>'
    '<span class="tag-name">问</span>'
    '</div>'
)

# 顶部居中胶囊：深海盐蓝渐变 + 白描边 + 柔影；灯泡线稿呼应本期人物的提问手势。
# 胶囊 top:42px、高 78px（含 2px 描边），墨迹底约 120px；标题组下移到 146px。
PRODUCT100_CSS = """
  /* ---- 栏目「产品100问」固定栏目头 ---- */
  .series-tag {
    position:absolute; left:50%; top:42px; transform:translateX(-50%);
    z-index:40; display:flex; align-items:center; justify-content:center;
    height:78px; padding:0 34px 0 26px; border-radius:999px;
    color:#FBFDF8; white-space:nowrap;
    background:linear-gradient(135deg, var(--badge-a) 0%, var(--badge-b) 52%, var(--badge-c) 100%);
    border:2px solid rgba(255,255,255,.94);
    box-shadow:0 14px 26px rgba(var(--ink-rgb),.22), 0 4px 8px rgba(var(--ink-rgb),.08),
      inset 0 2px 0 rgba(255,255,255,.32), inset 0 -6px 12px rgba(18,50,56,.16);
  }
  .series-tag .tag-bulb { width:36px; height:36px; margin-right:10px; color:#FFF6DD; flex:none; }
  .series-tag .tag-name {
    font-family:"Songti SC","STSong","Songti TC",serif;
    font-weight:900; font-size:41px; line-height:1; letter-spacing:.04em;
  }
  .series-tag .tag-num {
    font-family:"Helvetica Neue","Arial Black",Arial,sans-serif;
    font-weight:800; font-size:58px; line-height:1; letter-spacing:-.02em;
    color:#FFF3D2; margin:0 7px 4px;
  }

  /* ---- 与前缀栏目头配套：标题下移、微缩；人物固定在右下 ---- */
  .series-product100 .title { top:146px; }
  .series-product100 .l1-fit { font-size:280px; }
  .series-product100 .l2 { margin-top:18px; }
  .series-product100 .l2-fit { font-size:110px; }
"""

SERIES_PRESETS = {
    '产品100问': {
        'label': '产品100问',
        'action': 'ask_up',
        'style_pack': '海盐蓝',
        'stage_class': 'series-product100',
        'masthead_html': PRODUCT100_MASTHEAD,
        'css': PRODUCT100_CSS,
        # 该栏目固定只出 1 张，不是默认的 3 张动作各一张。
        'output_count': 1,
        # 用户明确不要两张独立卡片：整个栏目固定只用 1 张合并玻璃卡。
        'card_count': 1,
        # 1242×1660 基准下，单张合并卡放在左侧，首卡从 y≈610px 开始。
        'card_top_hint': 610,
        'card_width_hint': 380,
        'note': '人物固定右下（举手提问）；信息卡固定一张合并玻璃卡（x≈40、y≈610、w≈380、size m），不拆两张/多张。',
    },
}
