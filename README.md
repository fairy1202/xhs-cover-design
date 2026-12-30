# xhs-cover-design · 小红书封面设计技能

小红书 3:4 竖版封面技能：**配色沿用剪辑阶段定下的风格**，四张默认出图**同配色、同画面、同文案，只变底部信息区形式**，供用户四选一。可选模式还能出原先的顶部标题三版式。

完整画面居中放进圆角磨砂玻璃相框，顶部横向大标题；**满版渐变背景铺满整张 3:4 画布，无外层白色背景、圆角纸边或外投影；文字区、图片区与底部信息区以画布中心为原点等比外扩 1.12 倍**；不抠图、不撕纸、不美颜。

## 触发方式

对 Agent 说：

- 「做封面」
- 「出封面：<封面标题>」
- 「给这条视频做几张封面，标题是 <标题>」
- 「用这个视频生成封面」

默认一次输出：

- 4 张 1242×1660 封面（A / B / C / D，JPG + PNG）
- 1 张 `封面四选一对比.jpg`

四张封面**共用**：同一配色包、同一帧、同一组标题/金句、同一顶部居中排版、同一满版渐变背景。差异只在底部信息区：

| 版本 | 底部信息区形式 |
|---|---|
| A｜原版卡片 | 磨砂玻璃卡，标签 / 公式 / 辅助金句三行居中 |
| B｜无框居中 | 去掉卡片，短横线 + 三段文字直接落在渐变上（居中） |
| C｜无框左对齐 | 去掉卡片，左侧强调色竖线 + 三段左对齐文字 |
| D｜大字关键词 | 去掉卡片，将 `highlight` 关键词放大成第二视觉重心 |

> D 版要求 `highlight` 出现在 `insight` 末尾；批量脚本会检查，不满足时先调整选句，不会用假文案硬凑。

**最终交付规则**：用户选定 A / B / C / D 后，只保留所选的一张最终封面（默认 PNG），直接放到当前会话目录、与成片视频同级，命名为 `最终封面_<标题>.png`；不要保留单独的封面文件夹，未选中的候选封面、四选一对比图、选帧、日志与临时封面目录按清理规则删除。详见 [`SKILL.md`](SKILL.md)。

## 配色沿用剪辑阶段的选择

封面不重新判断配色，**不看视频画面、人物穿搭、内容气质**。直接沿用这支视频在剪辑阶段已经确认的配色包；只有找不到之前确认的配色时，才问用户用哪套。

海盐蓝 · 雾玫粉 · 杏桃香槟 · 薰衣月砂 · 森雾亚麻 · 晴空柔黄 · 竹月茶金

找法来源：剪辑时的 `--style-pack` / 对话确认 → 成片命名（如 `_雾玫粉字幕预览.mp4`）→ 方案或命令记录。旧名 `高级感` 视为海盐蓝；`配色方案_*`、样例图不是剪辑配色证据。详见 [`references/palette_guide.md`](references/palette_guide.md)，实际渐变/强调/玻璃色值见 [`references/style_spec.md`](references/style_spec.md)。**A/B/C/D 不得混用配色。**

参考图：原海盐蓝单张 [`assets/style_reference.jpg`](assets/style_reference.jpg)；默认底部四选 [`assets/bottom_reference.jpg`](assets/bottom_reference.jpg)；可选顶部三版式 [`assets/layout_reference.jpg`](assets/layout_reference.jpg)。

## 工作流程

1. **确认视频与标题**：标题用用户原话，只做断句，不改词。
2. **选 1 张主帧**：`pick_front_frames.py` 调用 ffmpeg + macOS Vision 筛正面人脸、输出候选 contact 图；Agent 看图挑 1 张正面自然的完整帧。四张都用它。
3. **提取一组金句**：`find_quotes.py` 从 `.srt` / 文案方案 / 口播稿 / plan JSON 提取候选；确定同一组 `insight` / `highlight` / `quote`，`highlight` 放 `insight` 末尾，绝不虚构。
4. **沿用剪辑配色**：直接使用这支视频剪辑阶段确认的配色包；不看画面、穿搭或内容气质重新判断，找不到时才问用户。
5. **渲染 4 张**：`render_cover_set.py` 默认一次输出 A/B/C/D，并生成 `封面四选一对比.jpg`。
6. **看图检查**：Agent 必须实际检查四张与对比图，再交付。
7. 用户回复 A / B / C / D 完成选择；选定后只保留最终 PNG，移到成片同级目录，删除 `封面方案/` 与其它候选文件。

## 脚本

```bash
# 1. 找正面候选帧（仍然只挑 1 张主帧，四张共用）
python3 scripts/pick_front_frames.py \
  --video "/path/video.mp4" --outdir "/path/选帧" \
  --interval 1.5 --top 18 --extract-top 8 --min-gap 4.0

# 2. 提取候选金句
python3 scripts/find_quotes.py \
  --video "/path/video.mp4" --root "/path/project" \
  --title "封面标题" --top 20

# 3. 默认渲染 A/B/C/D 四张底部形式（自动出四选一对比图）
python3 scripts/render_cover_set.py \
  --style-pack "海盐蓝" \
  --frame "/path/选帧/full/frame_01_00m15.0.png" \
  --kicker "一条视频看懂" \
  --headline "模型没变" --subhead "为什么别人效果更好？" \
  --tag "AI 智能体 · HARNESS" \
  --insight "智能体 = 模型 + Harness" --highlight "Harness" \
  --quote "模型决定上限 · Harness 决定你能多接近上限" \
  --outdir "/path/封面方案/20261230_模型没变"

# 可选：只重新渲染一张（正常交付请用批量脚本保持一致）
python3 scripts/render_cover.py \
  --style-pack "雾玫粉" --bottom-style bare --layout center \
  --frame "/path/选帧/full/frame_01_00m15.0.png" \
  --headline "模型没变" --subhead "为什么别人效果更好？" \
  --out "/path/封面B_无框居中"
```

默认会生成：

- `封面A_原版卡片.jpg / .png`
- `封面B_无框居中.jpg / .png`
- `封面C_无框左对齐.jpg / .png`
- `封面D_大字关键词.jpg / .png`
- `封面四选一对比.jpg`

### 可选：顶部标题三版式

如明确想看之前的顶部 A/B/C 三版式，显式传 `--set title`。此时输出 3 张 + 三选一对比图（底部统一原版卡片）：

```bash
python3 scripts/render_cover_set.py \
  --set title \
  --style-pack "海盐蓝" \
  --frame "/path/选帧/full/frame_01_00m15.0.png" \
  --headline "模型没变" --subhead "为什么别人效果更好？" \
  --tag "AI 智能体 · HARNESS" \
  --insight "智能体 = 模型 + Harness" --highlight "Harness" \
  --quote "模型决定上限 · Harness 决定你能多接近上限" \
  --outdir "/path/封面方案/20261230_模型没变_顶部三版"
```

## 依赖

- macOS（Vision + Songti SC 字体）
- Python 3
- Pillow、numpy、imageio-ffmpeg
- `swift`（系统自带，用于 Vision 扫描）

## 硬性约束

- 默认四张必须同配色、同帧、同文案、同顶部居中排版、同满版渐变背景；只允许底部信息区形式不同。
- 满版：画布四边不得保留外层白底、白边、圆角纸边或外投影；背景渐变与柔光斑铺满整张 3:4 画布。
- 外扩：文字区、玻璃照片区与底部信息区以画布中心为原点整体等比放大 1.12 倍，四周保留安全边距。
- 配色沿用剪辑阶段已确认的配色包，不根据画面、穿搭、内容气质重新选择；用户指定换色则遵从。
- 禁止抠图：使用完整视频帧，不裁掉人物与背景。
- 禁止撕纸边 / 毛边 / 纸纹；照片区域仍为圆角磨砂玻璃。
- 禁止竖排标题；标题必须横向。
- 禁止人脸美颜、磨皮、美白、瘦脸等修饰。
- 金句必须来自视频文案/字幕/用户提供文字，不编造。
- 一次必须出 4 张 + 四选一对比图，并实际看图检查后交付。
- 用户选定后只保留最终确认版本（默认 PNG），直接放在成片视频同级的会话目录，不保留单独封面文件夹。
