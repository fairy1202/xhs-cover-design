#!/usr/bin/env python3
"""
从视频中自动找正面人物候选帧。

流程：
  1) ffmpeg 按固定间隔抽低清候选帧；
  2) macOS Vision 检测每帧人脸，读取 yaw/roll/pitch；
  3) 按“正面程度 + 脸部大小 + 画面居中”打分，按时间间隔去重；
  4) 输出候选 contact 图、shortlist.json，并可抽取 top K 的全分辨率 PNG。

用法：
  python3 pick_front_frames.py --video "/path/video.mp4" --outdir "/path/选帧"
"""
import argparse, json, math, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

def ffmpeg_exe():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        exe = shutil.which('ffmpeg')
        if exe:
            return exe
        raise RuntimeError('需要 imageio-ffmpeg 或 ffmpeg')

def probe_video(path):
    try:
        import imageio_ffmpeg
        gen = imageio_ffmpeg.read_frames(path)
        meta = next(gen)
        gen.close()
        return float(meta.get('duration') or 0), tuple(meta.get('size') or (0, 0)), float(meta.get('fps') or 0)
    except Exception:
        exe = ffmpeg_exe()
        p = subprocess.run([exe, '-hide_banner', '-i', path], capture_output=True, text=True)
        m = re.search(r'Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)', p.stderr)
        dur = (int(m.group(1))*3600 + int(m.group(2))*60 + float(m.group(3))) if m else 0.0
        return dur, (0, 0), 0.0

def score_face(w, h, cx, cy, yaw, roll, pitch):
    # 非正面/侧脸/大幅歪头直接淘汰
    if abs(yaw) > 0.52 or abs(roll) > 0.48 or abs(pitch) > 0.82:
        return None
    front = math.exp(-0.5 * ((yaw / 0.26) ** 2 + (roll / 0.22) ** 2 + (pitch / 0.42) ** 2))
    size_s = min(1.0, w / 0.13)
    # Vision 的 cy 以左下角为原点；换算为画面从上往下的比例
    cy_top = 1.0 - cy
    center_s = math.exp(-0.5 * (((cx - 0.5) / 0.34) ** 2 + ((cy_top - 0.5) / 0.34) ** 2))
    return 100.0 * front + 10.0 * size_s + 4.0 * center_s

def fmt_time(t):
    m = int(t // 60); s = t - m * 60
    return f'{m:02d}:{s:04.1f}'

def make_contact(items, out_path, cols=3):
    if not items:
        return
    cell_w, cell_h = 390, 266
    thumb_w, thumb_h = 360, 203
    rows = (len(items) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * cell_w, rows * cell_h + 8), (248, 246, 240))
    d = ImageDraw.Draw(sheet)
    try:
        f = ImageFont.truetype('/System/Library/Fonts/Supplemental/Songti.ttc', 20, index=6)
    except Exception:
        f = ImageFont.load_default()
    for i, it in enumerate(items):
        im = Image.open(it['preview_path']).convert('RGB')
        im.thumbnail((thumb_w, thumb_h), Image.LANCZOS)
        x = (i % cols) * cell_w + (cell_w - im.width) // 2
        y = (i // cols) * cell_h + 8
        sheet.paste(im, (x, y))
        label = f"#{it['rank']}  {fmt_time(it['video_time_sec'])}  score {it['score']:.1f}  yaw {it['yaw']:.2f}"
        d.text(((i % cols) * cell_w + 18, y + thumb_h + 5), label, font=f, fill=(34, 59, 77))
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    sheet.save(out_path, quality=92, subsampling=0)

def extract_full(video, t, out_path):
    exe = ffmpeg_exe()
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    subprocess.run([exe, '-hide_banner', '-loglevel', 'error', '-ss', f'{t:.3f}', '-i', video,
                    '-frames:v', '1', out_path], check=True)

def main():
    ap = argparse.ArgumentParser(description='从视频中筛选正面人物候选帧（macOS Vision）')
    ap.add_argument('--video', required=True)
    ap.add_argument('--outdir', required=True)
    ap.add_argument('--interval', type=float, default=1.5, help='抽帧间隔（秒），默认1.5')
    ap.add_argument('--top', type=int, default=18, help='候选 contact 图显示数量，默认18')
    ap.add_argument('--extract-top', type=int, default=8, help='自动抽取全分辨率帧的数量，默认8')
    ap.add_argument('--min-gap', type=float, default=4.0, help='候选去重最小时间间隔（秒），默认4')
    args = ap.parse_args()

    video = os.path.abspath(args.video)
    outdir = os.path.abspath(args.outdir)
    os.makedirs(outdir, exist_ok=True)
    swift = shutil.which('swift')
    if not swift:
        raise RuntimeError('未找到 swift，无法调用 macOS Vision 检测人脸')
    script_dir = os.path.dirname(os.path.abspath(__file__))
    face_scan = os.path.join(script_dir, 'face_scan.swift')

    dur, size, fps = probe_video(video)
    tmp = tempfile.mkdtemp(prefix='xhs_cover_frames_')
    try:
        exe = ffmpeg_exe()
        pattern = os.path.join(tmp, 'f_%05d.jpg')
        cmd = [exe, '-hide_banner', '-loglevel', 'error', '-i', video,
               '-vf', f'fps=1/{args.interval},scale=640:-2', '-q:v', '3', pattern]
        subprocess.run(cmd, check=True)
        files = sorted(Path(tmp).glob('f_*.jpg'))
        if not files:
            raise RuntimeError('视频抽帧失败：没有生成候选帧')
        p = subprocess.run([swift, face_scan, tmp], capture_output=True, text=True, timeout=600)
        if p.returncode != 0:
            raise RuntimeError('Vision 人脸扫描失败：\n' + p.stderr[-1200:])
        rows = {}
        for line in p.stdout.splitlines():
            parts = line.split('\t')
            if len(parts) == 2 and parts[1] == 'NONE':
                rows[parts[0]] = None
            elif len(parts) >= 8:
                try:
                    rows[parts[0]] = tuple(float(x) for x in parts[1:8])
                except ValueError:
                    pass
        items = []
        for fp in files:
            vals = rows.get(fp.name)
            if not vals:
                continue
            w, h, cx, cy, yaw, roll, pitch = vals
            sc = score_face(w, h, cx, cy, yaw, roll, pitch)
            if sc is None:
                continue
            idx = int(fp.stem.split('_')[-1])
            tsec = idx * args.interval
            items.append({'time': tsec, 'score': sc, 'yaw': yaw, 'roll': roll, 'pitch': pitch,
                          'face_w': w, 'face_h': h, 'cx': cx, 'cy': cy, 'preview_src': str(fp)})
        items.sort(key=lambda x: (-x['score'], x['time']))
        # 时间间隔去重，保留不同时间段的候选表情，方便人工选 1 张最佳主帧
        picked, used = [], []
        for it in items:
            if all(abs(it['time'] - t0) >= args.min_gap for t0 in used):
                picked.append(it); used.append(it['time'])
            if len(picked) >= max(args.top, args.extract_top):
                break
        if not picked:
            raise RuntimeError('没有检测到可用的正面人脸。请确认视频里人物正面出现，或适当放宽阈值/手动选帧。')
        # 保存候选预览图到 outdir/preview
        prevdir = os.path.join(outdir, 'preview')
        os.makedirs(prevdir, exist_ok=True)
        final = []
        for i, it in enumerate(picked[:args.top], start=1):
            dst = os.path.join(prevdir, f"cand_{i:02d}_{fmt_time(it['time']).replace(':','m')}.jpg")
            shutil.copyfile(it['preview_src'], dst)
            final.append({'rank': i, 'video_time_sec': round(it['time'], 3), 'time_label': fmt_time(it['time']),
                          'score': round(it['score'], 2), 'yaw': round(it['yaw'], 4), 'roll': round(it['roll'], 4),
                          'pitch': round(it['pitch'], 4), 'face_w': round(it['face_w'], 4),
                          'face_h': round(it['face_h'], 4), 'preview_path': dst})
        make_contact(final, os.path.join(outdir, '候选正面帧_contact.jpg'))
        # 抽全分辨率帧
        frames_dir = os.path.join(outdir, 'full')
        for it in final[:max(0, args.extract_top)]:
            out_png = os.path.join(frames_dir, f"frame_{it['rank']:02d}_{fmt_time(it['video_time_sec']).replace(':','m')}.png")
            extract_full(video, it['video_time_sec'], out_png)
            it['full_path'] = out_png
        info = {'video': video, 'duration_sec': dur, 'size': list(size), 'fps': fps,
                'interval': args.interval, 'candidates': final,
                'contact_sheet': os.path.join(outdir, '候选正面帧_contact.jpg')}
        json_path = os.path.join(outdir, 'shortlist.json')
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(info, f, ensure_ascii=False, indent=2)
        print(json.dumps({'contact_sheet': info['contact_sheet'], 'shortlist_json': json_path,
                          'candidates': len(final), 'extracted_full_frames': min(args.extract_top, len(final))},
                         ensure_ascii=False))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

if __name__ == '__main__':
    main()
