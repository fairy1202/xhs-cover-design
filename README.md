# xhs-cover-design · 小红书封面设计技能

小红书 3:4 竖版封面设计技能。当前默认方案：**大标题 + 三种人物动作 + 动态信息卡**；配色沿用剪辑阶段确认的配色包（海盐蓝等七套之一）。

![三种人物动作版参考](assets/actions_reference.jpg)

## 默认交付

用户说「出封面」「再做一版封面」等时，一次默认输出 **3 张 1242×1660 PNG**，分别使用三个已登记人物动作：

| action | 动作 | 默认构图 |
|---|---|---|
| `hands_open` | 双手摊开，像在讲解 | 人物居中偏下 |
| `chin_a` | 托腮 / 手托下巴（照片 A） | 人物右下 |
| `chin_b` | 托腮 / 手托下巴（照片 B） | 人物右下 |

> **硬性流程：先文字方案，后出图。** 用户说「做封面」时先只交付 `封面文字方案.md`（大标题两行、高亮词、每张信息卡的逐条文字），等用户明确确认文字后才运行渲染脚本出这 3 张 PNG。确认前不生成任何图片/预览图/对比图。模板见 [`references/text_plan_template.md`](references/text_plan_template.md)。

**三张共同规则**

- 顶部保持**大标题**：两行标题，第一行大号强调色；第二行深墨色，关键词可高亮并加手绘下划线。不默认加「一条视频看懂」等小字眉题。
- **信息卡数量、位置、内容按当期内容动态调整**：1 张、2 张或更多；可左右分列、左侧上下排列，或合并成一张长卡。不要固定为两张。
- 配色沿用剪辑阶段确认的配色包，不按画面/穿搭重新选色；人物保持登记动作和比例，不美颜、不改手势。
- 交付 3 张候选；用户选定后只保留最终 PNG，放在成片同级的会话目录。

## 新增栏目：产品100问（2027-01-02）

![产品100问栏目样式参考（示例文案）](assets/series/product100_style_reference.png)

属于「产品100问」栏目时，不走默认三动作，改为栏目固定配置：

- **固定栏目名**：每张封面顶部居中显示「产品100问」胶囊栏目头。胶囊底色跟随本期封面配色包的 `badge` 渐变（杏桃香槟为暖杏棕渐变；海盐蓝为深青 `#458F93 → #2F6C72 → #1E4E55`）+ 白描边 + 柔影，左侧线稿灯泡；`产品`/`问` 为 Songti SC Black，`100` 为 Helvetica Neue Bold 米白色，数字单独强调。位置 `top:42px`、水平居中、高 78px。
- **固定人物**：只用 `assets/person-actions/product100_ask.png`（食指向上、像在提问），人物**水平居中、底部对齐**、高 1040px，不改手势/表情、不美颜；原图右上角的小灯泡贴纸不进入人物抠像。
- **固定输出**：只出 **1 张 1242×1660 PNG**，不再三动作各一张。仍然必须先给文字方案、等用户确认后才渲染。
- **无卡片**：不使用任何信息卡片（无小卡、无合并玻璃卡、无 badge/lead/big/quote/pill/icons 卡片元素）；封面只有栏目头、大标题和居中人物。当期文字收敛在大标题两行里。标题组下移到 `top:146px`（第一行上限 280px、第二行 110px）。
- **专用命令**：加 `--series 产品100问`，默认海盐蓝；`--action` 可省略（固定 `ask_up`），不能用其他动作，也不能用 `--cutout` / `--person-style` 覆盖人物。

```bash
python3 scripts/render_infocard_cover.py \
  --series 产品100问 \
  --headline "第一行|第二行" --highlight "第二行里的高亮词" \
  --out "/path/产品100问_<期号>_<标题>.png"
```

「产品100问」**不要传 `--cards-file`**；传了会被脚本拒绝。详细规则见 [`SKILL.md`](SKILL.md)，栏目文字方案模板见 [`references/text_plan_template_product100.md`](references/text_plan_template_product100.md)，参考图只演示样式、图中文案不是确认稿。

## 新增栏目：产品书单（2027-01-02）

![产品书单栏目样式参考（示例关键词，两张书封位留空）](assets/series/productbook_style_reference.png)

属于「产品书单」栏目时，同样不走默认三动作，改为栏目固定配置：

- **固定栏目名**：顶部居中胶囊「产品书单」，同一套深海盐蓝渐变 + 白描边 + 柔影；左侧线稿打开书本图标，`产品` 白色 Songti SC Black、`书单` 米白加粗强调；位置 `top:42px`、高 78px。
- **本期关键词**：每期只展示 1 个关键词，用 `--headline` 传入并作为大标题；必须是确认后的本期关键词，不编造、不另加其他文字。
- **固定人物**：只用 `assets/person-actions/productbook_stack.png`（抱着一摞书），人物右下、高 960px、底对齐；不美颜、不改动作、不裁掉手里的书。
- **书封展示区（红框区域）**：左侧整列固定放上下两张书封展示位，每格 `400×540`、上下间距 `16px`、自 `y≈480px` 起（总高约 1096px）。未传书封时每格显示「书封面展示位」占位；传 `--book-cover` 时按上/下顺序等比完整显示、不裁切，最多 2 张（重复传两次）。
- **无信息卡片**：封面只有固定栏目头、关键词大标题、书封展示区和抱书人物；不传 `--cards-file`。
- **固定输出**：1 张 1242×1660 PNG；仍是先文字方案、确认后渲染。

```bash
python3 scripts/render_infocard_cover.py \
  --series 产品书单 \
  --headline "<本期关键词>" \
  --book-cover "/path/本期上图书封.png" \
  --book-cover "/path/本期下图书封.png" \
  --out "/path/产品书单_<期号>_<关键词>.png"
```

`--book-cover` 可省略（保留两个展示位占位），最多传两次；示例图里的关键词只是示例。详细规则见 [`SKILL.md`](SKILL.md)，模板见 [`references/text_plan_template_productbook.md`](references/text_plan_template_productbook.md)。

## 新增栏目：DSH产品研究 / AI知识（沿用原来的封面样式）

![DSH产品研究栏目头参考（示例文案）](assets/series/dsh_research_style_reference.png)

![AI知识栏目头参考（示例文案）](assets/series/ai_knowledge_style_reference.png)

这两个栏目沿用**原来的封面样式**：默认三种人物动作 + 两行大标题 + 动态玻璃信息卡，每期各出 **3 张 1242×1660 PNG**，仍然先确认文字再渲染。

- **固定栏目头**：顶部居中同一套深海盐蓝渐变胶囊；「DSH产品研究」带线稿放大镜图标，`DSH` 米白无衬线粗体，「产品研究」白色宋体 Black；「AI知识」带四角星图标，`AI` 米白无衬线粗体，「知识」白色宋体 Black。
- **原样式保留**：大标题字号/字体、三动作、人物位置、动态信息卡皮肤都不变；栏目头让标题与星光装饰整体下移，卡片 JSON 仍按原坐标填写，脚本自动把卡片整体下移 82px 避开栏目头。
- **人物**：沿用默认三动作已登记抠像（`hands_open` / `chin_a` / `chin_b`），不新增固定人物；不套用产品100问/产品书单的无卡片或书封位版式。
- **命令**：`--series "DSH产品研究"` 或 `--series "AI知识"`，配合 `--action hands_open / chin_a / chin_b` 各渲染一次，`--cards-file` 必填。

```bash
python3 scripts/render_infocard_cover.py \
  --series "DSH产品研究" --action hands_open \
  --headline "第一行|第二行" --highlight "第二行高亮词" \
  --cards-file "/path/本期卡片.json" \
  --out "/path/DSH产品研究_<期号>_<标题>_双手摊开.png"
```

参考图只演示栏目头与原封面样式，图中示例文案不是任何一期的确认稿。

## 额外参考卡片样式：玻璃大卡＋金句＋关键词列

![玻璃大卡＋金句＋关键词列参考](assets/cards-examples/reference_big_glass_card_keywords.png)

新增于 2027-01-01。顶部大标题组；下方一大张玻璃卡（白描边、44px 圆角、白→中/底部玻璃渐变、柔影、内高光），卡内左上金句一行、左下关键词竖排（强调色小圆点）、右下人物（人物在卡前）。标题比较词「VS」用强调色无衬线粗体单独区分；关键词须来自正片/文案并经用户确认。完整参数与避坑见 [`SKILL.md`](SKILL.md) 与 [`references/infocard_spec.md`](references/infocard_spec.md)。

## 三图标关键词卡（2027-01-02）

信息卡只剩三个并列图标关键词时，拆成三张独立小卡（每张一个图标标签，不合并成三列卡）。`hands_open` 基准为 `x=20/441/862`、`y=556`、`w=360`、`size=s`、`rotate=-3/0/3`；卡片贴近人物，不要为了避让星芒把卡抬高。三卡占用原星芒区时，星芒整体上移 89px，落在标题与卡片之间：渲染时加 `--spark-shift-y -89`（默认 `0`，不影响其他版式）。示例 JSON 为 `assets/cards-examples/hands_open_three_icons.json`，仍须先确认文字方案。详见 [`SKILL.md`](SKILL.md)。

## 用法

```bash
# 0. 先写封面文字方案.md，用 present_files 展示并等用户确认文字（此步不渲染）
```

```bash
# 三张动作各渲染一张（示例：Harness）
python3 scripts/render_infocard_cover.py \
  --style-pack "海盐蓝" --action hands_open \
  --headline "Harness|B端产品经理的新机会" --highlight "新机会" \
  --cards-file assets/cards-examples/hands_open_plan1.json \
  --out "/path/方案1_双手摊开.png"

python3 scripts/render_infocard_cover.py \
  --style-pack "海盐蓝" --action chin_a \
  --headline "Harness|B端产品经理的新机会" --highlight "新机会" \
  --cards-file assets/cards-examples/chin_left_stack.json \
  --out "/path/方案2_托腮A.png"

python3 scripts/render_infocard_cover.py \
  --style-pack "海盐蓝" --action chin_b \
  --headline "Harness|B端产品经理的新机会" --highlight "新机会" \
  --cards-file assets/cards-examples/chin_left_stack.json \
  --out "/path/方案3_托腮B.png"

# 三图标拆三卡（双手摊开）：星芒上移，避免压住卡片
python3 scripts/render_infocard_cover.py \
  --style-pack "海盐蓝" --action hands_open \
  --headline "10分钟学会写 Skill|普通人能写 · 附会议纪要实操" --highlight "会议纪要" \
  --cards-file assets/cards-examples/hands_open_three_icons.json \
  --spark-shift-y -89 \
  --out "/path/三图标三卡_双手摊开.png"
```

- **配色包**：海盐蓝 / 雾玫粉 / 杏桃香槟 / 薰衣月砂 / 森雾亚麻 / 晴空柔黄 / 竹月茶金，七选一并沿用剪辑确认。
- **标题**：`--headline` 用 `|` 分两行；`--highlight` 必须原样出现在第二行，会变成强调色并加手绘下划线；两行自动缩到宽度 ≤1150px。
- **卡片**：由 JSON 描述，参考 [`assets/cards-examples/`](assets/cards-examples/)：
  - `hands_open_plan1.json`：左右双卡；
  - `chin_left_stack.json`：左侧上下双卡；
  - `single_merged_card.json`：所有信息合并为一张长卡；
  - `hands_open_three_icons.json`：三个图标关键词各自一张卡（`hands_open`，配 `--spark-shift-y -89`）。
- **卡片 block 类型**：`badge`、`lead`、`big`、`quote`、`pill`、`icons`（1–4 列）；可用图标见 [`references/infocard_spec.md`](references/infocard_spec.md)。
- 可选 `--cutout` 覆盖人物抠像、`--person-style` 覆盖人物 CSS 定位、`--spark-shift-y` 平移三枚星芒（默认 `0px`）。
- 栏目封面：`--series 产品100问`、`--series 产品书单`、`--series "DSH产品研究"`、`--series "AI知识"`。前两个栏目人物与栏目头已锁定，不要同时传 `--cutout` / `--person-style`；后两个沿用默认三动作/大标题/动态信息卡，需传 `--action` 与 `--cards-file`。
- 书封：仅「产品书单」支持 `--book-cover "/path/书封.png"`，可重复两次（上/下顺序）；不传则渲染上下两个「书封面展示位」占位。
- 需要新动作素材时：用户提供清晰照片 → `scripts/subject_mask.swift` 抠像 → 放入 `assets/person-actions/` 并更新 `render_infocard_cover.py` 的 `ACTION_PRESETS`。

## 文件

- `SKILL.md`：完整流程、三动作规则、动态卡片规则与检查清单
- `references/infocard_spec.md`：当前默认方案的详细规格与卡片 JSON 字段
- `references/text_plan_template.md`：封面文字方案模板（出图前必须先确认）
- `references/palette_guide.md`：七套配色的沿用规则与色板
- `references/style_spec.md`：旧版「双标题渐变区·人像破框」历史规格（回退用）
- `scripts/render_infocard_cover.py`：当前默认渲染器
- `scripts/infocard_template.html`：当前默认版式模板
- `scripts/render_cover.py`、`popout_template.html` 等：旧版回退
- `scripts/pick_front_frames.py`、`find_quotes.py`、`subject_mask.swift`：选帧 / 金句 / 新照片抠像辅助
- `assets/person-actions/`：默认三种人物动作透明抠像 + 产品100问专用 `product100_ask.png` + 产品书单专用 `productbook_stack.png`
- `assets/series/product100_style_reference.png`：产品100问栏目样式参考（示例文案）
- `assets/series/productbook_style_reference.png`：产品书单栏目样式参考（示例关键词，上下两张书封位留空）
- `assets/series/dsh_research_style_reference.png`、`assets/series/ai_knowledge_style_reference.png`：DSH产品研究 / AI知识栏目头参考（沿用原封面样式，示例文案）
- `scripts/series_presets.py`：四个栏目的固定栏目头、固定人物/动作、配套排布
- `references/text_plan_template_product100.md`：产品100问文字方案模板
- `references/text_plan_template_productbook.md`：产品书单文字方案模板
- `assets/cards-examples/`：双卡左右 / 左侧上下 / 单卡合并 / 三图标三卡示例 JSON，及 `reference_big_glass_card_keywords.png` 玻璃大卡＋关键词列参考图

## 依赖

- macOS、Python 3、Pillow、numpy、Google Chrome 或 Chromium（`CHROME_BIN` 可指定）
- 系统宋体 Songti SC；新动作素材抠像需 `swift`（Vision）

七套配色沿用同一版式的预览见 [`assets/palette_reference.jpg`](assets/palette_reference.jpg)；三种动作参考见 [`assets/actions_reference.jpg`](assets/actions_reference.jpg)。
