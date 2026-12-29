#!/usr/bin/env python3
"""
从项目里的字幕 / 文案 / 剪辑方案中提取候选金句，供封面底部信息卡使用。

用法：
  python3 find_quotes.py --video "/path/video.mp4" --root "/path/project" --title "模型没变，为什么别人效果更好？" --top 20
"""
import argparse, json, os, re, sys
from pathlib import Path
from difflib import SequenceMatcher

PUNCT_RE = re.compile(r'[\s\u3000]+')
TAG_RE = re.compile(r'<[^>]+>|\{[^}]+\}')
TIME_RE = re.compile(r'(\d{1,2}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d{1,2}):(\d{2}):(\d{2})[,.](\d{3})')
HOOK_WORDS = ['本质','其实','关键','才是','不是','而是','决定','等于','模型','智能体','harness','上限','下限','真正','区别','差距','核心','一句话','记住','为什么','怎么','价值','效率','问题','答案','方法','原则','规律','反而','只会','不如','就是','秘密','真相','误区','陷阱','思维','认知','能力','结果','原因']
FILLER = ['大家好','今天这期','这期视频','下期','点赞','关注','转发','收藏','评论区','一键三连','字幕','哈哈','嗯','然后呢','对不对','我是雨小洛','我们下期','谢谢观看','谢谢大家']

def clean_text(s):
    s = TAG_RE.sub('', s or '')
    s = s.replace('&nbsp;', ' ').replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
    s = re.sub(r'^[\-\*\u2022\u25cf\u2460-\u2473\s]+', '', s)
    s = re.sub(r'^\d+[\.、\)）]\s*', '', s)
    s = s.replace('**', '').replace('__', '').replace('`', '')
    s = re.sub(r'\s+', ' ', s).strip()
    return s

def parse_srt(path):
    text = Path(path).read_text(encoding='utf-8', errors='ignore').replace('\r\n', '\n').replace('\r', '\n')
    blocks = re.split(r'\n\s*\n', text)
    segs = []
    for b in blocks:
        lines = [l.strip() for l in b.split('\n') if l.strip()]
        if not lines: continue
        ti = next((i for i, l in enumerate(lines) if '-->' in l), None)
        if ti is None: continue
        m = TIME_RE.search(lines[ti])
        if not m: continue
        t = int(m.group(1))*3600 + int(m.group(2))*60 + int(m.group(3)) + int(m.group(4))/1000.0
        body = clean_text(' '.join(lines[ti+1:]))
        if body:
            for part in re.split(r'(?<=[。！？!?])', body):
                part = clean_text(part)
                if part: segs.append((t, part))
    return segs

def expand_windows(segs):
    """字幕通常按半句切分；生成 1–4 条连续字幕的候选窗口（<=44字），保留完整语义。"""
    out = []
    for i, (t0, _) in enumerate(segs):
        buf = ''
        for j in range(i, min(i + 4, len(segs))):
            if j > i and segs[j][0] - segs[j-1][0] > 4.0:
                break
            piece = segs[j][1]
            if buf and buf[-1] in '。！？!?；;':
                break
            buf += piece
            n = len(re.findall(r'[\u4e00-\u9fffA-Za-z0-9]', buf))
            if n > 44:
                break
            if n >= 7:
                out.append((t0, buf))
    return out

def parse_vtt(path):
    # 简单复用 srt 逻辑
    raw = Path(path).read_text(encoding='utf-8', errors='ignore')
    raw = re.sub(r'^WEBVTT.*', '', raw, flags=re.M)
    return parse_srt_text(raw)

def parse_srt_text(text):
    tmp = Path('/tmp/_xhs_quote_tmp.srt'); tmp.write_text(text, encoding='utf-8')
    try: return parse_srt(tmp)
    finally:
        try: tmp.unlink()
        except Exception: pass

def walk_strings(obj, out, parent_key=''):
    if isinstance(obj, dict):
        for k, v in obj.items():
            kl = str(k).lower()
            if isinstance(v, str) and any(w in kl for w in ['text','content','subtitle','caption','口播','quote','golden','金句']):
                out.append(v)
            else:
                walk_strings(v, out, str(k))
    elif isinstance(obj, list):
        for v in obj: walk_strings(v, out, parent_key)

def parse_json_text(path):
    try:
        obj = json.loads(Path(path).read_text(encoding='utf-8', errors='ignore'))
    except Exception:
        return []
    raw = []
    walk_strings(obj, raw)
    res = []
    for s in raw:
        s = s.replace('<br>', '。').replace('<br/>', '。')
        for part in re.split(r'[。！？!?\n]', s):
            part = clean_text(part)
            if part: res.append((0.0, part))
    return res

def parse_markdown_like(path):
    text = Path(path).read_text(encoding='utf-8', errors='ignore').replace('\r\n', '\n')
    out = []
    for line in text.split('\n'):
        line = line.strip()
        if not line or line.startswith('#') or set(line) <= set('-|: '): continue
        if line.startswith('|') and line.count('|') >= 2:
            cells = [clean_text(c) for c in line.strip('|').split('|')]
            cells = [c for c in cells if c]
            if not cells: continue
            # 口播文稿表通常最后一列是正文
            cand = cells[-1]
            if len(re.findall(r'[\u4e00-\u9fff]', cand)) >= 5:
                out.append((0.0, cand))
            continue
        if re.match(r'^[\-\*\+]\s+', line) or re.match(r'^\d+[\.、\)）]\s*', line):
            line = re.sub(r'^[\-\*\+]\s+|^\d+[\.、\)）]\s*', '', line)
        for part in re.split(r'(?<=[。！？!?])', line):
            part = clean_text(part)
            if len(re.findall(r'[\u4e00-\u9fff]', part)) >= 6:
                out.append((0.0, part))
    return out

def collect_files(video, root, explicit):
    files = []
    for p in explicit or []:
        if os.path.exists(p): files.append(os.path.abspath(p))
    dirs = []
    if root: dirs.append(os.path.abspath(root))
    if video:
        vp = os.path.abspath(video)
        dirs += [os.path.dirname(vp)]
    seen_d = set(); dirs2 = []
    for d in dirs:
        if d and d not in seen_d and os.path.isdir(d):
            seen_d.add(d); dirs2.append(d)
    exts = {'.srt', '.vtt', '.md', '.txt', '.json'}
    name_hints = ['字幕','subtitle','caption','transcript','文案','口播','逐字稿','脚本','plan']
    for d in dirs2:
        for cur, subdirs, files_ in os.walk(d):
            rel = os.path.relpath(cur, d)
            depth = 0 if rel == '.' else rel.count(os.sep) + 1
            if depth > 3:
                subdirs[:] = []; continue
            subdirs[:] = [x for x in subdirs if not x.startswith('.') and x not in ('node_modules','__pycache__','封面方案','探片')]
            for fn in files_:
                low = fn.lower()
                if not any(low.endswith(e) for e in exts): continue
                if not any(h in low for h in name_hints):
                    # .srt / .vtt 默认收；其它只收带关键词的
                    if not (low.endswith('.srt') or low.endswith('.vtt')): continue
                p = os.path.join(cur, fn)
                try:
                    if os.path.getsize(p) > 2_000_000: continue
                except OSError: continue
                if p not in files: files.append(p)
    return files

def parse_file(path):
    low = path.lower()
    if low.endswith('.srt'): return expand_windows(parse_srt(path))
    if low.endswith('.vtt'): return expand_windows(parse_vtt(path))
    if low.endswith('.json'): return parse_json_text(path)
    if low.endswith(('.md','.txt')): return parse_markdown_like(path)
    return []

def score_item(text, title):
    t = re.sub(r'\s+', '', text)
    chars = re.findall(r'[\u4e00-\u9fffA-Za-z0-9]+', text)
    n = len(''.join(chars))
    score = 0.0
    if len(re.findall(r'[\u4e00-\u9fff]', text)) < 5: return None
    if any(f in text for f in FILLER): score -= 4.5
    # 口语连接词开头的半句通常不是最佳金句
    if re.match(r'^(所以|那|但是|但|因为|然后|就是|而|而且|还有|如果|比如|其实你|你|我|他|她|它)', text): score -= 0.7
    # 明显截断的尾巴
    if text.endswith(('的','了','在','和','与','把','被','给','对','从','到','是','有','会','就','都','也','还','很','更')): score -= 0.8
    # 长度偏好
    if 14 <= n <= 34: score += 2.0
    elif 10 <= n <= 42: score += 1.0
    elif n < 8: score -= 1.5
    elif n > 52: score -= 3.0
    # 金句/观点标志词
    tl = text.lower()
    hits = sum(1 for w in HOOK_WORDS if w in tl)
    score += min(hits, 4) * 0.9
    if any(k in text for k in ['=', '＝', '才是', '不是', '而是', '决定', '等于', '本质', '其实', '真正']):
        score += 1.0
    # 与标题的关键词重合（2-gram + 英文词）
    if title:
        stop = set('的了是在和与及就都也还很太这那什么为什么怎样如何一个一条视频看懂我们你们他们')
        tchars = [c for c in re.findall(r'[\u4e00-\u9fff]', title) if c not in stop]
        grams = set(''.join(tchars[i:i+2]) for i in range(max(0,len(tchars)-1)))
        eng = [w.lower() for w in re.findall(r'[A-Za-z]{3,}', title)]
        ov = sum(1 for g in grams if g and g in text) + sum(1 for w in eng if w in tl)
        score += min(ov, 4) * 0.6
    # 数字/数据句略加分但避免纯数字
    if re.search(r'\d+(?:\.\d+)?%', text): score += 0.7
    if text.endswith(('？','?')): score -= 0.2
    if len(re.findall(r'[，,、]', text)) > 5: score -= 0.8
    return score

def main():
    ap = argparse.ArgumentParser(description='提取候选金句（来自字幕/文案/计划 JSON）')
    ap.add_argument('--video', default='')
    ap.add_argument('--root', default='.')
    ap.add_argument('--title', default='')
    ap.add_argument('--top', type=int, default=20)
    ap.add_argument('--file', action='append', help='可多次传入：显式指定字幕/文案文件')
    ap.add_argument('--json-out', default='')
    args = ap.parse_args()

    files = collect_files(args.video, args.root, args.file)
    all_items = []
    for f in files:
        try:
            segs = parse_file(f)
        except Exception:
            continue
        for t, text in segs:
            sc = score_item(text, args.title)
            if sc is None: continue
            all_items.append({'text': text, 'score': round(sc, 2), 'time_sec': t, 'time_label': '', 'source': os.path.basename(f)})
    if not all_items:
        print(json.dumps({'error': '未找到可用字幕/文案。请先提供字幕文件，或转写视频后重试。', 'searched_files': files}, ensure_ascii=False))
        sys.exit(2)
    # 去重：相似句保留分高者
    all_items.sort(key=lambda x: -x['score'])
    picked = []
    for it in all_items:
        norm = re.sub(r'[\s，。！？、,.!?：:；;“”"\'（）()]', '', it['text'])
        if any(SequenceMatcher(None, norm, re.sub(r'[\s，。！？、,.!?：:；;“”"\'（）()]', '', p['text'])).ratio() > 0.72 for p in picked):
            continue
        picked.append(it)
        if len(picked) >= args.top: break
    for it in picked:
        t = it['time_sec']; m = int(t // 60); s = t - m*60
        it['time_label'] = f'{m:02d}:{s:04.1f}' if t > 0 else ''
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(picked, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'# 候选金句（来自 {len(files)} 个文件，按分数排序）')
    print('# 来源文件：' + '、'.join(os.path.basename(x) for x in files))
    for i, it in enumerate(picked, 1):
        tl = f" {it['time_label']}" if it['time_label'] else ''
        print(f"{i:02d}. [{it['score']:.2f}]{tl} {it['text']}")

if __name__ == '__main__':
    main()
