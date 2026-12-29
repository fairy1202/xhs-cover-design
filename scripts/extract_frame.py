#!/usr/bin/env python3
"""在指定时间点从视频抽出一张完整无损帧。
用法：
  python3 extract_frame.py --video "/path/video.mp4" --time 15.0 --out "/path/frame.png"
"""
import argparse, os, shutil, subprocess

def ffmpeg_exe():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        exe = shutil.which('ffmpeg')
        if not exe: raise RuntimeError('需要 imageio-ffmpeg 或 ffmpeg')
        return exe

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--video', required=True)
    ap.add_argument('--time', type=float, required=True, help='秒')
    ap.add_argument('--out', required=True)
    args = ap.parse_args()
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    subprocess.run([ffmpeg_exe(), '-hide_banner', '-loglevel', 'error', '-ss', f'{args.time:.3f}',
                    '-i', args.video, '-frames:v', '1', args.out], check=True)
    print(os.path.abspath(args.out))

if __name__ == '__main__':
    main()
