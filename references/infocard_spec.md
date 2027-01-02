# 当前默认方案规格 · 大标题 + 三种人物动作 + 动态信息卡

> 2026-12-30 起生效。旧版「上下双标题渐变区 × 中部人像破框」见 `style_spec.md`（历史回退）。
> 参考图：`assets/actions_reference.jpg`；渲染器：`scripts/render_infocard_cover.py` + `scripts/infocard_template.html`。

## 1. 画布与默认输出

- 1242×1660 px（3:4）PNG，满版渐变背景，无外层白边、圆角纸边、外投影。
- 每次封面默认 **3 张**，分别用 `hands_open`、`chin_a`、`chin_b` 三个动作，各一张。
- 除非用户当次指定只做某一个动作或另给人物。
- 栏目「**产品100问**」是固定例外：只出 **1 张**，固定使用 `ask_up` 举手提问抠像，并带固定栏目头；见 3.1。
- 栏目「**产品书单**」是固定例外：只出 **1 张**，固定使用 `book_stack` 抱书抠像、顶部固定栏目头、每期 1 个关键词、左侧整列上下两张书封展示位；见 3.2。
- 栏目「**DSH产品研究**」「**AI知识**」沿用原来的 3 张动作 + 大标题 + 动态信息卡样式，只新增顶部固定栏目头；见 3.3。
- 配色沿用剪辑阶段确认的配色包（海盐蓝等七套）；颜色决定背景、墨色、强调色、玻璃卡颜色；不得自行换色。

## 2. 顶部大标题（三张共用）

- 位置：`top: 64px`，整行居中，宽度 1242px。
- 两行标题：`--headline "第一行|第二行"`。
  - 第一行：宋体 Black，上限 300px，行高 .84，字距 -.012em，颜色 accent；宽度超过 1150px 自动缩字号。
  - 第二行：宋体 Black，上限 118px，行高 1.1，字距 .004em，颜色 ink；宽度超过 1150px 自动缩。
  - 两行间距 20px。
- `--highlight`：第二行内原样出现的词切成 accent 色，并在其下方画手绘弧线（强调色，透明度约 .72）。示例：`Harness|B端产品经理的新机会` + `新机会`。
- 默认不加「一条视频看懂」之类顶部小字眉题。

## 3. 人物动作预设（三种默认 + 栏目专用）

| action | 透明抠像 | 位置 / 尺寸 | 备注 |
|---|---|---|---|
| `hands_open` | `assets/person-actions/hands_open.png` | `left:50%; bottom:0; width:950px; transform:translateX(-50%)` | 双手摊开，居中偏下；两只手都在画面内 |
| `chin_a` | `assets/person-actions/chin_a.png` | `right:0; bottom:0; height:850px` | 托腮 A，人物右下 |
| `chin_b` | `assets/person-actions/chin_b.png` | `right:0; bottom:0; height:850px` | 托腮 B，人物右下 |
| `ask_up` | `assets/person-actions/product100_ask.png` | `left:50%; bottom:0; height:1040px; transform:translateX(-50%)` | 举手提问、食指向上；**产品100问专用**，不进默认三动作 |
| `book_stack` | `assets/person-actions/productbook_stack.png` | `right:0; bottom:0; height:960px` | 抱着一摞书；**产品书单专用**，不进默认三动作 |

- 人物层 z-index 20；卡片 z-index 30（卡片压在前面，但不要挡脸、挡手）。
- 人物投影：`drop-shadow(0 24px 34px rgba(30,58,66,.22))` + `drop-shadow(0 4px 8px rgba(30,58,66,.10))`。
- 不美颜、不改脸、不改动作；人物只能来自内置抠像、项目已登记抠像或用户当次新图。新照片需先用 `subject_mask.swift` 抠像，再登记为新的 action。
- 可用 `--cutout` 覆盖当前动作的抠像，`--person-style` 覆盖 CSS 定位（临时微调用）。

### 3.1 栏目预设：「产品100问」

- 触发：当期视频/会话目录属于「产品100问」栏目；渲染时加 `--series 产品100问`。
- 固定输出 **1 张** 1242×1660 PNG；仍是「先文字方案、确认后出图」。
- **固定栏目头**：顶部水平居中、`top:42px`、高 78px（含 2px 白描边）、内边距 `0 34px 0 26px`、全圆角胶囊、`z-index:40`。
  - 文案固定为 `产品100问`：左侧 36px 线稿灯泡（`#FFF6DD`），`产品`/`问` Songti SC Black 41px，`100` Helvetica Neue Bold 58px、米白 `#FFF3D2`，数字两侧各 7px、基线略抬。
  - 底色用本期封面配色包的 `badge` 渐变，随配色包变化（海盐蓝 `#458F93 → #2F6C72 → #1E4E55`；杏桃香槟为暖杏棕渐变），不固定为海盐蓝深青；白描边、柔影、顶部内高光、底部内阴影；不得被标题/人物遮挡。每期位置和文案不变。
- **固定人物**：`ask_up` 只用 `product100_ask.png`（源图见项目 `海盐蓝封面示意图/人物动作/04_举手提问_原图.png`；抠像已归档同目录 `04_举手提问_抠像.png`），**水平居中、底对齐**：`left:50%; bottom:0; height:1040px; width:auto; transform:translateX(-50%)`。原图右上角灯泡贴纸不进入抠像。栏目模式禁止 `--action` 换成其他动作，禁止 `--cutout` / `--person-style` 覆盖。
- **标题配套**：`.title top:146px`；第一行上限 280px、第二行 110px、两行间距 18px；其余字重、配色、高亮与下划线规则同默认方案。宽度仍由脚本压到 ≤1150px。
- **不使用任何卡片**（2027-01-02 用户最终确认）：封面只有固定栏目头、当期大标题和居中人物；没有信息卡、小卡片、合并玻璃卡，也没有 `badge` / `lead` / `big` / `quote` / `pill` / `icons` 元素。渲染不传 `--cards-file`；脚本会拒绝给该栏目传卡片文件。当期文字只放在大标题两行里。
- **配色**：`--style-pack` 可省略，栏目默认海盐蓝；若当期剪辑已确认其他配色包，显式传入并沿用。
- 实现：`scripts/series_presets.py`（栏目头 HTML/CSS、`ask_up` 绑定、标题偏移）；模板占位 `$series_css` / `$series_html` / `$stage_class`。
- 参考图：`assets/series/product100_style_reference.png`（示例标题、居中人物、无卡片，仅用于样式参考，不是任何一期确认稿）。

### 3.2 栏目预设：「产品书单」

- 触发：当期视频/会话目录属于「产品书单」栏目；渲染时加 `--series 产品书单`。
- 固定输出 **1 张** 1242×1660 PNG；仍是「先文字方案、确认后出图」。
- **固定栏目头**：与产品100问相同的顶部居中胶囊（`top:42px`、高 78px、水平居中、深海盐蓝渐变 + 白描边 + 柔影），文案固定为 `产品书单`；左侧 38px 线稿打开书本图标（`#FFF6DD`），`产品` Songti SC Black 41px 白色，`书单` Songti SC Black 46px 米白 `#FFF3D2`。
- **本期关键词**：每期只展示 1 个关键词，用 `--headline` 传入，作大标题：`.title top:146px`；第一行上限 300px（强调色 Songti SC Black；两行时第二行上限 110px、间距 18px）。宽度自动压到 ≤1150px。关键词必须来自当期文案并获确认，不编造。
- **固定人物**：`book_stack` 只用 `productbook_stack.png`（源图见项目 `海盐蓝封面示意图/人物动作/05_抱书推荐_原图.png`；抠像同目录 `05_抱书推荐_抠像.png`），人物右下、`height:960px`、底对齐；保留手里的一摞书，不美颜、不改动作、不裁书。栏目模式禁止换 action，禁止 `--cutout` / `--person-style` 覆盖。
- **书封展示区（红框区域）**：固定左侧整列 **上下两张** 书封展示位；`.book-stack` 起点 `left:56px; top:480px; width:400px`，每格 `400×540px`、上下 `16px` 间距，总高约 `1096px`（覆盖用户红框约 `x:56–456 / y:480–1576`）。每格圆角 30px、白玻璃描边与柔影、`z-index:15`。未传 `--book-cover` 时每格显示线稿书本 +「书封面展示位」占位；传 `--book-cover` 时按从上到下顺序以 `<img>` 等比完整显示（`object-fit:contain`，白底，不裁切），最多 2 张（可重复传两次）。不传书封或用户明确确认占位时，才保留占位态。用户后改为「一本大书封/其他数量」时不得自行套用两张版式，需先改预设并确认。
- **不使用任何卡片**：`card_count=0`，不传 `--cards-file`；除关键词外不增加金句/标签/卡片；脚本会拒绝给该栏目传卡片文件。
- **配色**：`--style-pack` 可省略，栏目默认海盐蓝；沿用当期剪辑确认的配色包时可显式传入。
- 实现：`scripts/series_presets.py`（`book_stack` 绑定、栏目头、上下两张书封展示位、CSS）；模板占位 `$series_css` / `$series_html` / `$series_extra_html` / `$stage_class`。`--book-cover` 仅产品书单支持，可重复两次。
- 参考图：`assets/series/productbook_style_reference.png`（示例关键词「产品思维」，上下两张书封位留空；仅用于样式参考，不是任何一期确认稿）。模板见 `references/text_plan_template_productbook.md`。

### 3.3 沿用原样式的栏目：「DSH产品研究」/「AI知识」

- 触发：当期视频/会话目录属于这两个栏目之一；渲染加 `--series "DSH产品研究"` 或 `--series "AI知识"`，并明确传 `--action hands_open / chin_a / chin_b`。每期各出 **3 张** 1242×1660 PNG，`--cards-file` 必填；仍是先文字方案/确认后出图。
- **固定栏目头**：顶部居中同一套深海盐蓝渐变胶囊（`top:42px`、高 78px、水平居中、白描边、柔影、内高光、`z-index:40`）。
  - DSH产品研究：左侧 36px 线稿放大镜/调研图标（`#FFF6DD`），`DSH` Helvetica Neue Bold 52px 米白 `#FFF3D2`，`产品研究` Songti SC Black 41px 白色。
  - AI知识：左侧 36px 四角星图标（`#FFF6DD`），`AI` Helvetica Neue Bold 52px 米白 `#FFF3D2`，`知识` Songti SC Black 41px 白色。
- **原样式不变**：动作/人物位置仍用默认三动作（hands_open 居中偏下、chin_a/chin_b 右下），标题仍为两行大字（第一行上限 300px、第二行 118px、行距 20px、高亮手绘下划线），卡片仍用原玻璃卡皮肤与动态数量/位置。
- **为栏目头让位**：`.title top` 从 64px 下移到 146px；星光装饰（`.spark`）`margin-top:82px`；卡片由脚本在 `build_card` 中对 `y` 统一加 `card_y_offset=82`（卡片 JSON 仍按原默认坐标填写）。人物层不动。
- **不锁人物**：沿用默认允许的 `--cutout` / `--person-style` 临时覆盖；不使用产品100问/产品书单的无卡片或书封位规则。
- 实现：`scripts/series_presets.py` 的 `TAGGED_ORIGINAL_CSS`、`DSH_RESEARCH_MASTHEAD`、`AI_KNOWLEDGE_MASTHEAD` 及对应 `SERIES_PRESETS`；渲染器 `build_card(..., y_offset=...)`。
- 参考图：`assets/series/dsh_research_style_reference.png`、`assets/series/ai_knowledge_style_reference.png`（示例文案，沿用原封面样式；不是任何一期确认稿）。文字方案仍用 `references/text_plan_template.md`。

## 4. 动态信息卡

### 4.1 核心规则

- **数量**：1 张、2 张或更多都可以；按内容多少决定，不固定两张。例：
  - 左右双卡（人物居中时）：`hands_open_plan1.json`
  - 左侧上下双卡（人物右下时）：`chin_left_stack.json`
  - 所有要点合并一张长卡：`single_merged_card.json`
- **位置**：用 `x`、`y` 绝对定位；`w` 宽度；`rotate` 轻微倾斜（示例 ±2–3°）。
- **内容**：每张卡片内由有序 block 组成；同一张卡片里可按内容任意组合 block。
- 卡片位置应避开人物脸部、手势与主要轮廓；若必须交叠，让卡片在人物前方自然遮挡袖子/肩部，不能挡脸或挡手。
- 三张动作封面的标题必须相同；核心文案原则上相同，卡片布局可按人物站位微调（例如人物居中时左右分列，人物右下时卡片收到左侧）。
- 卡片样式：白色→暖白→薄荷玻璃斜向渐变；圆角 38/42/44px（对应 size s/m/l）；2px 白描边；柔和投影 + 内高光。不要另造绿色描边、深色卡等新样式。
- 标题和卡片保持留白：卡片不要压住标题下划线，不要超出 1242×1660 画布。
- 栏目「DSH产品研究」「AI知识」：卡片 JSON 的 `y` 仍按原默认坐标填写，渲染时自动整体 +82px；其标题/星光也相应下移，保持原来的相对关系。

### 4.2 卡片 JSON 字段

```json
[
  {
    "x": 20, "y": 556, "w": 360, "size": "s", "rotate": -3,
    "blocks": [
      {"type": "badge", "text": "H"},
      {"type": "lead", "text": "好的 Harness 会"},
      {"type": "big", "text": "越做越薄"},
      {"type": "quote", "lines": ["AI 改变的是执行者，", "不变的是怎么管好执行者"]}
    ]
  }
]
```

- 顶层：cards 数组，或 `{"cards":[...]}`。
- 卡片字段：`x`,`y`,`w`（px，必填），`size`=`s|m|l`（默认 m），`rotate`（度，默认 0），`blocks`（必填，非空）。
- `blocks` 类型：

| type | 字段 | 用途 |
|---|---|---|
| `badge` | `text` | 一个字母徽章，如 `H`；深青色渐变圆角块 |
| `lead` | `text` | 重点词前的小号引导行，如「好的 Harness 会」 |
| `big` | `text` | 大号强调色重点词，如「越做越薄」 |
| `quote` | `lines`（数组）或 `text`（用 `|` 分隔） | 辅助金句，1–2 行居中 |
| `pill` | `text` | 深青色胶囊标签，如「全是你的老朋友」 |
| `icons` | `columns`（1–4）、`items[{icon,label}]` | 图标 + 标签网格 |

- 可用 `icon`：`shield`（权限）、`flow`（流程）、`network`（集成/网络）、`document`（审计/文档）、`code`、`flame`、`layers`、`check`、`spark`。
- 若下一条内容需要新图标，可在 `render_infocard_cover.py` 的 `ICONS` 里加 SVG path，并更新本表。

### 4.3 三种尺寸（s / m / l）的排版参数

| 元素 | s（小卡，示例 w≈360） | m（中卡，示例 w≈500） | l（大卡，示例 w≈540） |
|---|---|---|---|
| 卡片 padding | 32 34 30 | 40 44 36 | 46 48 40 |
| 圆角 | 38 | 42 | 44 |
| badge | 78×66, 50px | 92×80, 58px | 104×88, 64px |
| lead（上间距 / 字号） | 10 / 36 | 12 / 44 | 12 / 48 |
| big（上间距 / 字号） | 2 / 70 | 2 / 90 | 2 / 100 |
| quote（上间距 / 字号） | 18 / 24 | 18 / 26 | 22 / 28 |
| pill（上间距 / 字号） | 14 / 25 | 16 / 28 | 16 / 30 |
| icons（上间距 / 图标 / 标签） | 22 / 64 / 25 | 24 / 78 / 28 | 30 / 88 / 31 |

- 每张卡片的第一个 block 会自动去掉顶部间距；后续 block 用上间距排列。
- 卡片宽高由内容自动撑开；`x/y` 是旋转前的左上角，旋转围绕卡片中心。

### 4.4 已测试的版式示例

- **方案1（hands_open）**：人物居中偏下；左卡 `x20 y556 w360 size s rotate -3` 放 H/lead/big/quote，右卡 `x858 y556 w360 size s rotate 3` 放 pill/icons（2 列）。见 `assets/cards-examples/hands_open_plan1.json`。
- **右下人物（chin_a / chin_b）**：左侧上下两张卡 `x36`；第一张 `y520 w500 size m rotate -2`（H/lead/big/quote），第二张 `y956 w500 size m rotate 2`（pill/icons 2 列）。见 `assets/cards-examples/chin_left_stack.json`。
- **合并单卡（可选）**：`x30 y520 w540 size l rotate -2`，按 badge → lead → big → pill → icons（4 列）→ quote 排列；见 `assets/cards-examples/single_merged_card.json`。不是默认，但可用于验证卡数/位置/内容动态调整。
- **三图标三卡（2027-01-02 用户确认）**：当卡片只剩三个并列图标关键词时，拆成 3 张独立 `size=s` 卡片，每张只放 1 个 `icons`、`columns: 1`；不要合成一张三列卡。`hands_open` 基准为 `x20/441/862`、`y556`、`w360`、`rotate -3/0/3`，见 `assets/cards-examples/hands_open_three_icons.json`。卡片应下移贴近人物，卡底到头顶约留 35–40px；不要为了避让星芒把三卡抬到 `y352` 造成人物上方大片空白。三卡占用星芒区时将星芒整体上移 89px（原 `top 559/520/608` → `470/431/519`），使其落在标题与卡片之间且不压卡；渲染器对应参数为 `--spark-shift-y -89`，默认 `0`，其他版式不变。

- **玻璃大卡＋金句＋关键词列（2027-01-01 新增参考，用户确认）**：顶部同款大标题；下方一张 1092×1192 的大玻璃卡（`left:76px; top:414px`）（白色 2px 描边、44px 圆角、白→中/底部玻璃渐变、柔影与内高光）；卡内左上放金句一行（现行确认版：「能力向上 价值下沉」，中间用空格、不用逗号），左下关键词竖排（PingFang SC semibold，强调色小圆点），右下人物（示例为托腮A，人物在卡片前方）；不用黑色线框、不用小卡片。关键词须来自当期正片/文案并获用户确认。参考图：`assets/cards-examples/reference_big_glass_card_keywords.png`。
- **样式避坑（2027-01-01 总结）**：草图/参考图只约束结构、不替换玻璃卡皮肤，禁止黑色线条框；标题与卡片间距收紧（标题组 `top≈82px`、卡片 `top≈414px`，字底到卡沿约 60–80px）；金句按确认稿一行空格断句、不加逗号（本样式：「能力向上 价值下沉」）；比较词「VS」用强调色无衬线粗体单独区分；关键词须来自正片并经用户确认。

## 5. 配色 token

七套配色沿用 `scripts/cover_palettes.py`。海盐蓝当前已确认：
- 背景：`#DBEBE7 → #E9F2EB → #F7F7F0 → #F4EEE2 → #EFE4D3`（含右上白色、左下暖光、左上浅蓝光晕）
- ink `#234247`；accent `#2F6C72`；glass `#CDE4DF`
- badge / pill 渐变：`#458F93 → #2F6C72 → #1E4E55` 系
- 卡片：`rgba(255,255,255,.95) → rgba(250,248,240,.93) → rgba(233,242,236,.93)`

其他六套配色使用同一版式，颜色由 `cover_palettes.get_theme()` 的 ink/accent/glass/mid/bottom/stops 派生。配色规则见 `palette_guide.md`。

## 6. 质量检查

- 3 张均 1242×1660，分别为三种动作；
- 产品100问：只有 1 张，人物为 `ask_up`；顶部居中「产品100问」栏目头完整清晰、每期同位置同皮肤；人物水平居中、底对齐，头/手/脸完整；**完全无信息卡片**；
- 产品书单：只有 1 张，人物为 `book_stack`；顶部居中「产品书单」栏目头完整清晰、每期同位置同皮肤；大标题=确认后的本期关键词；左侧整列上下两张 `400×540` 书封展示位完整不遮挡（自 y≈480 起、间距 16px），真实书封等比不裁切（或确认保留占位）；**完全无信息卡片**；
- 栏目「DSH产品研究」「AI知识」：各 3 张（hands_open / chin_a / chin_b）；顶部固定栏目头正确（DSH产品研究=放大镜+DSH；AI知识=四角星+AI），标题/星光/卡片均下移 82px 后不重叠，仍保留原动态信息卡样式；
- 顶部大标题完整，不缩小到难读，不压人物/卡片；
- 人物手势完整：双手摊开的两只手都在画内；托腮动作的胳膊、手、脸没有被截断；
- 卡片按内容动态排布：宁可合并成一张，也不要为了凑两张硬拆；不要溢出或遮脸遮手；
- 三个图标并列时按「三图标三卡」各拆一张卡；星芒避开卡片，不能压住标题、卡片或人物脸部；
- 背景为确认配色，无白边/外投影/纸边；
- 金句/要点来自视频文案，不编造。
