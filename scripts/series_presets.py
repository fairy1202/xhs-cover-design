#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""栏目级封面预设。

栏目预设负责「不随每期内容变化」的事：
  1. 固定栏目名（文案不可被当期命令行覆盖）；
  2. 固定人物抠像（该栏目只用自己的登记动作）；
  3. 固定栏目名的样式、位置，以及与之配套的标题/人物默认排布。

每期变化的内容（关键词/大标题、书封图片等）仍由当期封面文字方案确认后传入。
"""

# 各栏目共用的栏目头胶囊基础样式：badge 渐变随封面配色包变化 + 白描边 + 柔影。
SERIES_TAG_CSS = """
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
  .series-tag .tag-book { width:38px; height:38px; margin-right:11px; color:#FFF6DD; flex:none; }
  .series-tag .tag-research { width:36px; height:36px; margin-right:11px; color:#FFF6DD; flex:none; }
  .series-tag .tag-spark { width:36px; height:36px; margin-right:11px; color:#FFF6DD; flex:none; }
  .series-tag .tag-name {
    font-family:"Songti SC","STSong","Songti TC",serif;
    font-weight:900; font-size:41px; line-height:1; letter-spacing:.04em;
  }
  .series-tag .tag-strong { color:#FFF3D2; font-size:46px; letter-spacing:.03em; }
  .series-tag .tag-latin {
    font-family:"Helvetica Neue","Arial Black",Arial,sans-serif;
    font-weight:800; font-size:52px; line-height:1; letter-spacing:-.02em;
    color:#FFF3D2; margin:0 9px 4px 0;
  }
  .series-tag .tag-num {
    font-family:"Helvetica Neue","Arial Black",Arial,sans-serif;
    font-weight:800; font-size:58px; line-height:1; letter-spacing:-.02em;
    color:#FFF3D2; margin:0 7px 4px;
  }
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

# 顶部居中胶囊；灯泡线稿呼应本期人物的提问手势。
# 胶囊 top:42px、高 78px（含 2px 描边），墨迹底约 120px；标题组下移到 146px。
PRODUCT100_CSS = SERIES_TAG_CSS + """
  /* ---- 栏目「产品100问」固定栏目头 ---- */
  /* 栏目头沿用本期配色包的 badge 渐变变量（如杏桃香槟即暖杏棕渐变），不固定为海盐蓝深青 */
  /* 标题下移、微缩；人物水平居中 */
  .series-product100 .title { top:146px; }
  .series-product100 .l1-fit { font-size:280px; }
  .series-product100 .l2 { margin-top:18px; }
  .series-product100 .l2-fit { font-size:110px; }
"""

# 栏目「产品书单」：顶部固定栏目头，下方大关键词，左侧书封展示位，人物右下。
BOOKLIST_MASTHEAD = (
    '<div class="series-tag" role="img" aria-label="固定栏目：产品书单">'
    '<svg class="tag-book" viewBox="0 0 48 48" fill="none" stroke="currentColor" '
    'stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M24 13 C19 9 12 8 6 9 V37 C12 36 19 37 24 41 '
    'C29 37 36 36 42 37 V9 C36 8 29 9 24 13 Z"/>'
    '<path d="M24 13 V41"/>'
    '<path d="M11 16 C15 15.6 18 16.4 21 18 M11 23 C15 22.6 18 23.4 21 25 '
    'M11 30 C15 29.6 18 30.4 21 32"/>'
    '<path d="M27 18 C30 16.4 33 15.6 37 16 M27 25 C30 23.4 33 22.6 37 23 '
    'M27 32 C30 30.4 33 29.6 37 30"/>'
    '</svg>'
    '<span class="tag-name">产品</span><span class="tag-name tag-strong">书单</span>'
    '</div>'
)

BOOKLIST_BOOK_PLACEHOLDER = (
    '<div class="book-placeholder">'
    '<svg viewBox="0 0 64 64" fill="none" stroke="currentColor" stroke-width="2.4" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<rect x="13" y="7" width="38" height="50" rx="5"/>'
    '<path d="M23 7 V57"/><path d="M32 22 H43 M32 30 H43"/>'
    '</svg>'
    '<span>书封面展示位</span>'
    '</div>'
)

# 用户 2027-01-02 红框批注：左侧整列都用于展示书封面。
# 红框高度约 1090px，正好容纳上下两张 400×540 的标准竖版书封（16px 间距）。
BOOKLIST_BOOK_SLOTS = (
    '<div class="book-stack" role="img" aria-label="书封面展示区（上下两张）">'
    '<div class="book-slot">' + BOOKLIST_BOOK_PLACEHOLDER + '</div>'
    '<div class="book-slot">' + BOOKLIST_BOOK_PLACEHOLDER + '</div>'
    '</div>'
)

BOOKLIST_CSS = SERIES_TAG_CSS + """
  /* ---- 栏目「产品书单」：大关键词 + 左侧整列书封展示区（上下两张） ---- */
  .series-booklist .title { top:146px; }
  .series-booklist .l1-fit { font-size:300px; }
  .series-booklist .l2 { margin-top:18px; }
  .series-booklist .l2-fit { font-size:110px; }

  .book-stack {
    position:absolute; left:56px; top:480px; width:400px;
    z-index:15; display:flex; flex-direction:column; gap:16px;
  }
  .book-slot {
    position:relative; width:400px; height:540px; flex:none;
    border-radius:30px; overflow:hidden;
    background:linear-gradient(160deg, rgba(255,255,255,.58) 0%, rgba(255,255,255,.30) 100%);
    border:2px solid rgba(255,255,255,.95);
    box-shadow:0 30px 48px rgba(var(--ink-rgb),.18), 0 10px 20px rgba(var(--ink-rgb),.08),
      inset 0 2px 0 rgba(255,255,255,.9), inset 0 -22px 44px rgba(var(--glass-rgb),.14);
    display:flex; align-items:center; justify-content:center;
  }
  .book-slot > img { width:100%; height:100%; object-fit:contain; display:block; background:#fff; }
  .book-placeholder {
    display:flex; flex-direction:column; align-items:center; justify-content:center;
    gap:22px; color:rgba(var(--accent-rgb),.58);
  }
  .book-placeholder svg { width:112px; height:112px; opacity:.74; }
  .book-placeholder span {
    font-family:"PingFang SC","Helvetica Neue",sans-serif;
    font-weight:600; font-size:29px; letter-spacing:.12em; white-space:nowrap;
    color:rgba(var(--accent-rgb),.64);
  }
"""

# 两个「沿用原封面样式」的栏目：原三动作 + 原大标题 + 原动态信息卡，仅新增固定栏目头。
# 栏目头占 82px；标题与装饰、卡片整体下移 82px，其余字号/人物/卡片皮肤保持默认。
TAGGED_ORIGINAL_CSS = SERIES_TAG_CSS + """
  .series-tagged-original .title { top:146px; }
  .series-tagged-original .spark { margin-top:82px; }
"""

DSH_RESEARCH_MASTHEAD = (
    '<div class="series-tag" role="img" aria-label="固定栏目：DSH产品研究">'
    '<svg class="tag-research" viewBox="0 0 48 48" fill="none" stroke="currentColor" '
    'stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<circle cx="20" cy="20" r="12"/>'
    '<path d="M29 29 L41 41"/>'
    '<path d="M14 17 H26 M14 22 H23"/>'
    '</svg>'
    '<span class="tag-latin">DSH</span><span class="tag-name">产品研究</span>'
    '</div>'
)

AI_KNOWLEDGE_MASTHEAD = (
    '<div class="series-tag" role="img" aria-label="固定栏目：AI知识">'
    '<svg class="tag-spark" viewBox="0 0 48 48" fill="currentColor" stroke="none" aria-hidden="true">'
    '<path d="M24 3 C26 15 31 20 43 24 C31 28 26 33 24 45 '
    'C22 33 17 28 5 24 C17 20 22 15 24 3 Z"/>'
    '</svg>'
    '<span class="tag-latin">AI</span><span class="tag-name">知识</span>'
    '</div>'
)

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
        # 用户最终确认：栏目不使用任何信息卡片。
        'card_count': 0,
        'note': '人物水平居中、底对齐（举手提问）；不使用任何信息卡片，封面只有栏目头＋大标题＋人物。',
    },
    '产品书单': {
        'label': '产品书单',
        'action': 'book_stack',
        'style_pack': '海盐蓝',
        'stage_class': 'series-booklist',
        'masthead_html': BOOKLIST_MASTHEAD,
        'css': BOOKLIST_CSS,
        'output_count': 1,
        'card_count': 0,
        # 红框区域＝上下两张 400×540 书封位；有真实书封时 --book-cover 可重复传入并等比完整显示。
        'book_slot_html': BOOKLIST_BOOK_SLOTS,
        'book_placeholder_html': BOOKLIST_BOOK_PLACEHOLDER,
        'book_slot_count': 2,
        'note': '人物右下（抱书推荐）；顶部固定栏目头，大标题是本期关键词，左侧整列上下两张书封展示位，不使用信息卡片。',
    },
    'DSH产品研究': {
        'label': 'DSH产品研究',
        'actions': ['hands_open', 'chin_a', 'chin_b'],
        'style_pack': '海盐蓝',
        'stage_class': 'series-tagged-original',
        'masthead_html': DSH_RESEARCH_MASTHEAD,
        'css': TAGGED_ORIGINAL_CSS,
        'output_count': 3,
        # 沿用默认大标题+动态信息卡；卡片 y 坐标整体 +82px 避开栏目头与下移后的标题。
        'card_y_offset': 82,
        'lock_person': False,
        'note': '沿用原来的三动作+大标题+动态信息卡样式；顶部固定栏目头「DSH产品研究」，每期三张动作各一张。',
    },
    'AI知识': {
        'label': 'AI知识',
        'actions': ['hands_open', 'chin_a', 'chin_b'],
        'style_pack': '海盐蓝',
        'stage_class': 'series-tagged-original',
        'masthead_html': AI_KNOWLEDGE_MASTHEAD,
        'css': TAGGED_ORIGINAL_CSS,
        'output_count': 3,
        'card_y_offset': 82,
        'lock_person': False,
        'note': '沿用原来的三动作+大标题+动态信息卡样式；顶部固定栏目头「AI知识」，每期三张动作各一张。',
    },
}
