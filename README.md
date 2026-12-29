# xhs-cover-design · 小红书封面设计技能

固定风格的小红书 3:4 竖版封面技能：**薄荷奶白玻璃横版方案**。

浅薄荷青 → 奶白 → 暖燕麦连续渐变、完整视频帧居中放进圆角磨砂玻璃相框、顶部横向大标题、底部磨砂玻璃金句卡；不抠图、不撕纸、不美颜。

## 触发方式

对 Agent 说：

- 「做封面」
- 「出封面：<封面标题>」
- 「给这条视频做 3 张封面，标题是 <标题>」

一次固定输出：

- 3 张 1242×1660 封面（A / B / C，JPG + PNG）
- 1 张 `封面三选一对比.jpg`

3 张使用同一标题与同一锁定版式，差异来自：

1. 从视频里自动筛出的 3 张不同正面自然表情帧；
2. 从视频字幕/文案/口播稿里提取的 3 组金句信息。

## 工作流程

1. **确认视频与标题**：标题用用户原话，只做断句，不改词。
2. **选正面帧**：`pick_front_frames.py` 调用 ffmpeg + macOS Vision，按 yaw / roll / pitch 筛正面人脸，输出候选 contact 图；Agent 看图挑 3 张。
3. **补金句**：`find_quotes.py` 从 `.srt` / 文案方案 / 口播稿 / plan JSON 提取候选金句，绝不虚构。
4. **渲染 3 张**：`render_cover.py` 按锁定版式输出 A/B/C。
5. **对比图**：`compare_covers.py` 拼成三选一，交付前 Agent 必须实际看图检查。
6. 用户回复 A / B / C 完成选择。

## 锁定配色

| 用途 | 色值 |
|---|---|
| 外框 / 奶油白高光 | `#FDFDFA` |
| 顶部浅薄荷青 | `#DFEEEB` |
| 上段过渡 | `#E7F1EE` / `#F0F5F0` |
| 中段奶白 | `#F7F8F1` |
| 下段奶油米 | `#F8F3E9` / `#F4EFE7` |
| 底部暖燕麦 | `#F2EADF` |
| 浅薄荷玻璃胶囊 | `#CDE4DF` |
| 主文字深松石墨绿 | `#234247` |
| 强调色深薄荷青 | `#2F6C72` |

完整规格见 `references/style_spec.md`，视觉参考见 `assets/style_reference.jpg`。

## 脚本

```bash
# 1. 找正面候选帧（输出 contact 图 + shortlist.json + 全分辨率帧）
python3 scripts/pick_front_frames.py \
  --video "/path/video.mp4" --outdir "/path/选帧" \
  --interval 1.5 --top 18 --extract-top 8 --min-gap 4.0

# 2. 提取候选金句
python3 scripts/find_quotes.py \
  --video "/path/video.mp4" --root "/path/project" \
  --title "封面标题" --top 20

# 3. 渲染单张封面（会同时输出 .jpg / .png）
python3 scripts/render_cover.py \
  --frame "/path/选帧/full/frame_01_00m15.0.png" \
  --kicker "一条视频看懂" \
  --headline "模型没变" --subhead "为什么别人效果更好？" \
  --tag "AI 智能体 · HARNESS" \
  --insight "智能体 = 模型 + Harness" --highlight "Harness" \
  --quote "模型决定上限 · Harness 决定你能多接近上限" \
  --out "/path/封面方案/封面A_定睛微笑"

# 4. 生成三选一对比图
python3 scripts/compare_covers.py \
  --inputs A.jpg B.jpg C.jpg \
  --labels "A｜定睛微笑" "B｜自然说话" "C｜轻松坚定" \
  --title "封面三选一" --out "/path/封面三选一对比.jpg"
```

## 依赖

- macOS（Vision + Songti SC 字体）
- Python 3
- Pillow、numpy、imageio-ffmpeg
- `swift`（系统自带，用于 Vision 扫描）

## 硬性约束

- 禁止抠图：使用完整视频帧，不裁掉人物与背景。
- 禁止撕纸边 / 毛边 / 纸纹；边缘必须是圆角磨砂玻璃。
- 禁止竖排标题；标题必须横向居中。
- 禁止人脸美颜、磨皮、美白、瘦脸等修饰。
- 金句必须来自视频文案/字幕/用户提供文字，不编造。
- 一次必须出 3 张 + 对比图，并实际看图检查后交付。
