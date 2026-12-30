# xhs-cover-design · 小红书封面设计技能

小红书 3:4 竖版封面技能：海报已锁定 **「上下双标题渐变区 × 中部人像破框」居中对称方案**。海盐蓝、雾玫粉、杏桃香槟、薰衣月砂、森雾亚麻、晴空柔黄、竹月茶金 **七套配色共用同一套版式，只换颜色**；配色沿用这支视频剪辑阶段确认的配色包，不按画面或穿搭重新选色。

![海盐蓝已确认方案](assets/scheme_reference.jpg)

## 已锁定的版式

| 区域（1242×1660） | 内容 |
|---|---|
| 顶部 0–600px | 标题渐变背景区：主标题 1–2 行（宋体 Black、居中）＋强调色副标题；默认**不加**「一条视频看懂」等小字眉题 |
| 中部 600–1130px | 完整 16:9 视频画面带，横向铺满、无玻璃相框 |
| 人物 | 从同一帧透明抠出上身，居中站在画面带底边，头顶向上破框约 180px，柔和投影，不磨皮/美白 |
| 底部 1130–1660px | 底部标题渐变背景区：短横线＋标签＋核心金句（关键词浅玻璃胶囊）＋辅助金句，居中 |

![七套配色同一方案](assets/palette_reference.jpg)

## 默认交付

- **1 张 1242×1660 PNG**（不再默认出四选一/底部 A–D 版本）。
- 用户选定后只保留确认的 PNG，直接放在成片同级目录，命名 `最终封面_<标题>.png`；不保留封面文件夹。
- 默认不加顶部小字眉题；标题最多两行，用 `|` 显式断行。

## 触发方式

对 Agent 说：

- 「做封面」「出封面：<封面标题>」
- 「给这条视频做封面，标题是 <标题>」
- 「帮我做个小红书封面」

## 用法

```bash
# 1. 找 1 张正面、完整、适合抠像的帧
python3 scripts/pick_front_frames.py \
  --video "/path/video.mp4" --outdir "/path/选帧" \
  --interval 1.5 --top 18 --extract-top 8 --min-gap 4.0

# 2. 从字幕/文案里取金句
python3 scripts/find_quotes.py \
  --video "/path/video.mp4" --root "/path/project" \
  --title "封面标题" --top 20

# 3. 渲染封面（自动 Vision 抠像 + 自动无缝视频带 + 自动适配文字宽度）
python3 scripts/render_cover.py \
  --style-pack "海盐蓝" \
  --frame "/path/选帧/full/frame_02_00m18.0.png" \
  --headline "Harness|B端产品经理的新机会" \
  --subhead "权限、流程、集成、审计，全是你的老朋友" \
  --tag "B端产品经理 · HARNESS" \
  --insight "好的 Harness 会越做越薄" --highlight "越做越薄" \
  --quote "AI 改变的是执行者，不变的是怎么管好执行者" \
  --out "/path/最终封面_Harness，B端产品经理的新机会.png"

# 可选：单独预生成/检查抠像和视频带
python3 scripts/popout_assets.py --frame "/path/frame.png" --outdir "/path/popout_assets"
```

- `--style-pack` 七选一：海盐蓝 / 雾玫粉 / 杏桃香槟 / 薰衣月砂 / 森雾亚麻 / 晴空柔黄 / 竹月茶金。
- 可选 `--subhead-size 88 --subhead-weight 900` 把副标题放大加粗成重点；默认字号/字重不变。
- 可选 `--title-fill` 让标题按顶部可用背景区域动态放大、争取占满；两行长度差异大时自动使用不同字号（长行撑满宽度、短行用剩余高度放大）。
- 可选 `--cutout` 传入已经抠好的人像透明 PNG（例如要保留原画面里的椅背时）。
- 自动抠像不理想时，可先用抠图工具生成透明人像，再用 `--cutout "/path/person_cutout.png"` 传入。
- `compare_covers.py` 可用于可选的多图（例如七套配色）对比。

## 依赖

- macOS（Vision 前景遮罩 + 系统宋体 `Songti SC`）
- Python 3、Pillow、numpy、imageio-ffmpeg
- `swift`（系统/Xcode CLT 自带）
- Google Chrome 或 Chromium（无头渲染）；找不到时设置 `CHROME_BIN`

## 文件

- `SKILL.md`：给 Agent 的完整流程、参数与硬性规则
- `references/style_spec.md`：锁定版式、字号与组件几何
- `references/palette_guide.md`：七套配色与沿用规则
- `scripts/render_cover.py`：主渲染器（统一居中 A 版）
- `scripts/popout_assets.py`、`scripts/subject_mask.swift`：透明人像与视频带
- `scripts/compare_covers.py`、`scripts/cover_palettes.py` 等：辅助工具
- `assets/`：已确认方案参考图、七套配色参考

## 硬性约束

- 七套配色共用同一版式、字体、字号规则与组件几何；只换颜色。
- 配色沿用剪辑阶段确认，不重新判断；用户明确换色才换。
- 顶部默认无小字眉题。
- 人物来自本视频完整帧，只做透明抠像和柔和投影；禁止美颜/磨皮/美白、白边贴纸。
- 视频画面完整、不裁边、不加玻璃相框。
- 标题横向、最多两行、不改词；金句来自视频字幕/文案，`highlight` 必须原样出现在 `insight` 中。
- 输出 1242×1660 PNG；最终只保留确认版本，直接放成片同级目录，不保留封面文件夹。
