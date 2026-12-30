---
name: xhs-cover-design
description: 小红书封面设计（当前默认：海盐蓝系「大标题 + 三种人物动作 + 动态信息卡」）。当用户说「出封面」「做封面」「再做一版封面」「做几张封面」「封面设计」「封面方案」时触发。默认用技能内已登记的三种人物动作抠像各出一张，共 3 张 1242×1660 PNG：双手摊开（人物居中偏下）、托腮A（人物右下）、托腮B（人物右下）；三张顶部都保持大标题。信息卡（信息块）的位置、内容和数量按当期实际标题、金句与要点动态设计——可以是 1 张、2 张或更多，可左右分列、左侧上下排列或合并成长卡，不固定为两张。配色沿用剪辑阶段确认的配色包（海盐蓝等七套之一），不按画面/穿搭重新选色；不美颜、不改人物动作。脚本为 render_infocard_cover.py + cards JSON；旧版「双标题渐变区·人像破框」仅作历史回退。
agent_created: true
---

# 小红书封面设计 · 大标题 + 人物动作 + 动态信息卡（当前默认）

![三种人物动作版参考](assets/actions_reference.jpg)

## 当前默认规则

- **每次出封面默认输出 3 张，1242×1660 PNG**：用以下三种已登记人物动作各出一张；除非用户当次明确指定只做某一个动作或另给人物。
- **三张顶部都保持大标题**：如 `Harness / B端产品经理的新机会`。两行用 `|` 分隔；第一行大号强调色，第二行深墨色，可把关键词改为强调色并加手绘下划线。
- **卡片（信息块）完全按内容动态调整**：
  - 数量：1 张、2 张或更多；
  - 位置：左右分列、左侧上下排列、单卡左置、上方横排等都可以；
  - 内容/分组：按当期实际标题、金句、要点拆组或合并，**不要为了凑两张而硬拆，也不要固定两张**；
  - 参考样例（`assets/cards-examples/`）：`hands_open_plan1.json`（双卡左右）、`chin_left_stack.json`（左侧两张上下）、`single_merged_card.json`（所有内容合并成一张长卡）。
- **配色沿用剪辑阶段确认的配色包**（海盐蓝、雾玫粉、杏桃香槟、薰衣月砂、森雾亚麻、晴空柔黄、竹月茶金）；当前已确认主色为海盐蓝。配色决定背景、墨色、强调色和玻璃卡颜色。
- 人物来自技能内置的三张透明抠像；**保持原有动作、比例和表情，不美颜、不改手势**。要换新手势需用户提供新照片，并同步登记动作素材。
- 第一次交付 3 张候选；用户选定某一张后，按最终交付规则只保留所选最终 PNG（直接放当前会话目录、与成片同级），其余候选/选帧/临时文件清掉。

## 人物动作素材

| action | 动作 | 抠像文件 | 默认构图 | 参考封面 |
|---|---|---|---|---|
| `hands_open` | 双手摊开、像在讲解 | `assets/person-actions/hands_open.png` | 人物居中偏下，双手露出 | `方案1`（`hands_open_plan1.json`） |
| `chin_a` | 托腮 / 手托下巴（照片A） | `assets/person-actions/chin_a.png` | 人物右下 | `chin_left_stack.json` |
| `chin_b` | 托腮 / 手托下巴（照片B） | `assets/person-actions/chin_b.png` | 人物右下 | `chin_left_stack.json` |

- 动作原图、抠像源文件在本机项目 `海盐蓝封面示意图/人物动作/`；技能内置的是同一批透明抠像。
- 要加新动作时：用户提供清晰正面照片 → 抠成透明 PNG（保留原始像素，不美颜）→ 放入 `assets/person-actions/` → 更新 `render_infocard_cover.py` 的 ACTION_PRESETS 与本表。

## 工作流程

### 第 1 步：确认素材与配色

- 标题、金句/重点内容：优先来自当期视频字幕、文案方案、旧封面或用户原话；允许压缩、去口头禅、调标点，不得编造。
- 视频配色：直接沿用剪辑阶段确认的配色包；找不到才问用户「这条视频之前剪辑用的是哪套配色？」。当前示例为海盐蓝。

### 第 2 步：决定大标题与高亮

- 标题用 `|` 明确分成两行；例如 `Harness|B端产品经理的新机会`、`20个AI信息源|帮你猛猛学AI`。
- 第一行自动用强调色大字；第二行深墨色；`--highlight` 给第二行里的关键词上强调色并加手绘下划线（必须原样出现在第二行，如 `新机会`）。
- 两行都会自动缩到宽度 ≤1150px；仍建议每行简洁、不写超长句。
- 默认不加「一条视频看懂」之类顶部小字眉题。

### 第 3 步：按实际内容设计卡片 JSON

卡片由 JSON 描述（参考 `references/infocard_spec.md`）：

```json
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
      {"icon":"shield","label":"权限"},
      {"icon":"flow","label":"流程"},
      {"icon":"network","label":"集成"},
      {"icon":"document","label":"审计"}
    ]}
  ]}
]
```

- 字段：`x/y/w` 为该卡片左上角坐标与宽度；`size` 为 `s` / `m` / `l`；`rotate` 为轻微倾斜角度。
- block 类型：`badge`（字母徽章）、`lead`（金句前导小行）、`big`（大字重点）、`quote`（多行辅助金句）、`pill`（胶囊标签）、`icons`（图标 + 标签网格，`columns` 1–4）。
- 可用图标：`shield`、`flow`、`network`、`document`、`code`、`flame`、`layers`、`check`、`spark`。
- 位置原则：人物在中间时卡片可左右分列；人物在右下时卡片可放左侧上下或合并成长卡。不要让卡片挡住脸或手；三张动作封面应保持相同的标题和核心文案；卡片布局可按人物站位微调。
- **不要固定卡片数量或版式**：一句话能集中表达就合并一张；多个要点才拆成两张或多张。

### 第 4 步：三张人物动作封面分别渲染

```bash
python3 scripts/render_infocard_cover.py \
  --style-pack "海盐蓝" \
  --action hands_open \
  --headline "Harness|B端产品经理的新机会" --highlight "新机会" \
  --cards-file assets/cards-examples/hands_open_plan1.json \
  --out "/path/方案1_Harness_人物居中双手摊开.png"

python3 scripts/render_infocard_cover.py \
  --style-pack "海盐蓝" \
  --action chin_a \
  --headline "Harness|B端产品经理的新机会" --highlight "新机会" \
  --cards-file assets/cards-examples/chin_left_stack.json \
  --out "/path/方案A_Harness_右下人物_托腮A.png"

python3 scripts/render_infocard_cover.py \
  --style-pack "海盐蓝" \
  --action chin_b \
  --headline "Harness|B端产品经理的新机会" --highlight "新机会" \
  --cards-file assets/cards-examples/chin_left_stack.json \
  --out "/path/方案B_Harness_右下人物_托腮B.png"
```

- `hands_open` 的默认人物是居中偏下（width 950px、底对齐）；`chin_a`/`chin_b` 是右下（height 850px、底对齐）。可用 `--cutout`、`--person-style` 临时覆盖人物或定位。
- 可选 `--cards-file assets/cards-examples/single_merged_card.json` 验证「多块内容合并一张长卡」；也可自己写卡片 JSON。

### 第 5 步：检查三张成品

- [ ] 共 3 张，1242×1660 PNG，分别为 `hands_open`、`chin_a`、`chin_b`；
- [ ] 顶部都是同款大标题，第一行强调色、第二行深色，高亮/下划线正确；
- [ ] 人物动作完整：双手摊开时两只手都在画面内；托腮时手/下巴关系自然；无裁断袖子、无重影、无美颜；
- [ ] 卡片数量/位置/内容与当期实际内容相符，不挡脸、不挡手、不溢出画布；
- [ ] 背景满版海盐蓝渐变，无白边/圆角纸边/外投影；
- [ ] 文字无错字、无被裁切、无压边。

### 第 6 步：交付

- 首次交付 3 张候选 PNG；用户选定后只保留选中的最终图，放在当前会话目录（与成片同级）；其他候选与中间文件按清理规则删除。
- 命名示例：`最终封面_<标题>_<动作>.png`；用户指定名字时从其指定。

## 快捷命令

| 脚本 | 用途 |
|---|---|
| `scripts/render_infocard_cover.py` | **当前默认**：大标题 + 人物动作 + 动态信息卡（三张动作各一） |
| `assets/cards-examples/*.json` | 双卡左右 / 左侧上下双卡 / 合并单卡 示例 |
| `scripts/pick_front_frames.py` | 找视频正面帧（旧流程仍可用） |
| `scripts/find_quotes.py` | 从字幕/文案找金句 |
| `scripts/subject_mask.swift` | 新照片透明抠像（macOS Vision） |
| `scripts/render_cover.py` | **历史回退**：旧「上下双标题渐变区 × 人物破框」方案 |
| `scripts/cover_palettes.py` | 七套配色 token；不要另造颜色 |

## 依赖

- macOS、Python 3、Pillow、numpy、Google Chrome / Chromium（`CHROME_BIN` 可指定）；
- 系统字体 Songti SC；如要生成新动作素材还需要 `swift`（Vision 遮罩）。

## 历史方案

- 旧默认「上下双标题渐变区 × 中部人像破框」及脚本 `render_cover.py`、`popout_template.html` 等保留作回退，仅在用户明确要求旧版时使用；相关规格见 `references/style_spec.md`。
- 旧版四选一、玻璃相框方案已移除。

## 参考文件

- 三种动作 + 参考封面：`assets/actions_reference.jpg`
- 七套配色同版式预览：`assets/palette_reference.jpg`
- 配色沿用规则：`references/palette_guide.md`
- 新方案详细规格与 JSON 字段：`references/infocard_spec.md`
- 旧版版式说明（历史）：`references/style_spec.md`
