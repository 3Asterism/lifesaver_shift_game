"""
Phase 2 资产构建脚本：
1. 从下载的高清视频帧中精确裁剪 32 级表情光谱图标（统一 128x128 RGBA，去纯黑背景）
2. 从下载的视频干净音轨中截取 8 档危险度 BGM + 通关舒缓 BGM（无缝淡入淡出循环）+ 原版急诊电话铃声
3. 合成干净的 UI 与交互提示音效 (WAV)
4. 输出分级配置文件 assets/tiers.json
"""
import json
import math
import os
import struct
import subprocess
import wave
from pathlib import Path
from PIL import Image
import imageio_ffmpeg

ROOT = Path(r"C:\Users\A3ter1sm\.gemini\antigravity\scratch\lifesaver_shift_game")
RAW = ROOT / "assets_raw"
ASSETS = ROOT / "assets"
EXPR_DIR = ASSETS / "expressions"
BGM_DIR = ASSETS / "audio" / "bgm"
SFX_DIR = ASSETS / "audio" / "sfx"

for d in (EXPR_DIR, BGM_DIR, SFX_DIR):
    d.mkdir(parents=True, exist_ok=True)

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def extract_expressions():
    """从 cardio_0001.png 底部 32 级光谱条精确裁剪并整理为 32 张 128x128 RGBA 图标。"""
    src = Image.open(RAW / "frames" / "cardio_0001.png").convert("RGBA")
    # 黑色光谱栏精确区域：x=40..1040, y=1214..1360
    bar = src.crop((40, 1214, 1040, 1360))
    bw, bh = bar.size

    def find_segments(y0, y1, min_width=18, merge_gap=5):
        segs = []
        in_seg = False
        start = 0
        for x in range(bw):
            has_fg = any(sum(bar.getpixel((x, y))[:3]) > 42 for y in range(y0, y1))
            if has_fg and not in_seg:
                in_seg = True
                start = x
            elif not has_fg and in_seg:
                in_seg = False
                if x - start >= 6:
                    segs.append([start, x])
        if in_seg and bw - start >= 6:
            segs.append([start, bw])
        # 合并同一个图标内被黑色间隙割裂的片段（如墨镜/骷髅双眼）
        merged = []
        for s in segs:
            if merged and s[0] - merged[-1][1] <= merge_gap:
                merged[-1][1] = s[1]
            else:
                merged.append(s)
        return [tuple(m) for m in merged if m[1] - m[0] >= min_width]

    row0 = find_segments(4, bh // 2 - 2, min_width=24, merge_gap=2)
    row1 = find_segments(bh // 2 + 2, bh - 4, min_width=24, merge_gap=2)
    print(f"Detected icons: row0={len(row0)}, row1={len(row1)}")

    all_boxes = [(x0, 4, x1, bh // 2 - 2) for x0, x1 in row0] + [
        (x0, bh // 2 + 2, x1, bh - 4) for x0, x1 in row1
    ]

    # 如果超过 32 个，均匀采样保留首尾共 32 个
    if len(all_boxes) > 32:
        indices = [round(i * (len(all_boxes) - 1) / 31) for i in range(32)]
        all_boxes = [all_boxes[i] for i in indices]
    elif len(all_boxes) < 32:
        raise RuntimeError(f"Expected >=32 icons, got {len(all_boxes)}")

    preview = Image.new("RGBA", (16 * 80, 2 * 80), (18, 22, 28, 255))

    for idx, (x0, y0, x1, y1) in enumerate(all_boxes, start=1):
        cell = bar.crop((max(0, x0 - 3), max(0, y0 - 2), min(bw, x1 + 3), min(bh, y1 + 2)))
        # 紧缩裁剪非黑区域
        px = cell.load()
        cw, ch = cell.size
        minx, miny, maxx, maxy = cw, ch, 0, 0
        for yy in range(ch):
            for xx in range(cw):
                r, g, b, a = px[xx, yy]
                if r + g + b > 36:
                    minx = min(minx, xx)
                    miny = min(miny, yy)
                    maxx = max(maxx, xx)
                    maxy = max(maxy, yy)
        if maxx > minx and maxy > miny:
            cell = cell.crop((max(0, minx - 2), max(0, miny - 2), min(cw, maxx + 3), min(ch, maxy + 3)))

        # 温和去除外围纯黑背景（保留表情内部黑色线条：仅从四角泛洪去黑）
        cell = flood_remove_black(cell, threshold=34)

        # 等比缩放居中放入 128x128 画布
        canvas = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
        cell.thumbnail((112, 112), Image.Resampling.LANCZOS)
        ox = (128 - cell.width) // 2
        oy = (128 - cell.height) // 2
        canvas.paste(cell, (ox, oy), cell)
        canvas.save(EXPR_DIR / f"tier_{idx:02d}.png")

        # 写入预览图
        thumb = canvas.resize((68, 68), Image.Resampling.LANCZOS)
        r_idx = (idx - 1) // 16
        c_idx = (idx - 1) % 16
        preview.paste(thumb, (c_idx * 80 + 6, r_idx * 80 + 6), thumb)

    preview.save(EXPR_DIR / "_preview_grid.png")
    print(f"Saved 32 expressions + _preview_grid.png to {EXPR_DIR}")


def flood_remove_black(im: Image.Image, threshold: int = 34) -> Image.Image:
    """从图像四条边做 BFS 泛洪，仅把外部纯黑背景变透明，保留表情内部的黑色轮廓与眼睛。"""
    im = im.copy()
    w, h = im.size
    px = im.load()
    visited = [[False] * w for _ in range(h)]
    queue = []

    def is_bg(x, y):
        r, g, b, a = px[x, y]
        return r < threshold and g < threshold and b < threshold

    for x in range(w):
        for y in (0, h - 1):
            if is_bg(x, y) and not visited[y][x]:
                visited[y][x] = True
                queue.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if is_bg(x, y) and not visited[y][x]:
                visited[y][x] = True
                queue.append((x, y))

    head = 0
    while head < len(queue):
        cx, cy = queue[head]
        head += 1
        px[cx, cy] = (0, 0, 0, 0)
        for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
            if 0 <= nx < w and 0 <= ny < h and not visited[ny][nx] and is_bg(nx, ny):
                visited[ny][nx] = True
                queue.append((nx, ny))
    return im


def extract_bgm_and_phone():
    """从下载的干净音轨中无损截取 8 档危险度 BGM 循环片段 + 通关 BGM + 急诊电话铃声。"""
    clips = [
        # (文件名, 源音频, 起始秒, 持续秒, 音量倍率)
        ("bgm_tier1_calm.ogg", "BV18H1ZzVELX.audio.m4a", 637.2, 10.5, 0.85),       # 轻快木琴
        ("bgm_tier2_mild.ogg", "BV15CyVz4E2L.audio.m4a", 6.2, 14.5, 0.80),         # 明朗钢琴律动
        ("bgm_tier3_caution.ogg", "BV15CyVz4E2L.audio.m4a", 24.5, 18.0, 0.85),     # 悬疑弦乐+钢琴
        ("bgm_tier4_tense.ogg", "BV18H1ZzVELX.audio.m4a", 429.5, 18.0, 0.72),      # 紧张节奏低音
        ("bgm_tier5_high.ogg", "BV15CyVz4E2L.audio.m4a", 122.2, 16.0, 0.80),       # 急促钢琴小提琴
        ("bgm_tier6_severe.ogg", "BV18H1ZzVELX.audio.m4a", 481.2, 9.2, 0.82),      # 诡异八音盒
        ("bgm_tier7_critical.ogg", "BV18H1ZzVELX.audio.m4a", 491.5, 11.0, 0.72),   # 极危高频警报
        ("bgm_tier8_fatal.ogg", "BV18H1ZzVELX.audio.m4a", 532.0, 14.0, 0.85),      # 沉重缓慢悲伤钢琴
        ("bgm_debrief_chill.ogg", "BV18H1ZzVELX.audio.m4a", 675.2, 14.0, 0.85),    # 交班舒缓 Lo-fi
    ]
    for out_name, src_name, ss, dur, vol in clips:
        src_path = RAW / src_name
        dst_path = BGM_DIR / out_name
        fade_out_start = max(0.5, dur - 0.8)
        af = f"volume={vol},afade=t=in:st=0:d=0.6,afade=t=out:st={fade_out_start:.2f}:d=0.8"
        cmd = [
            FFMPEG, "-y", "-ss", str(ss), "-t", str(dur),
            "-i", str(src_path),
            "-af", af, "-ac", "2", "-ar", "44100",
            "-c:a", "libvorbis", "-q:a", "5",
            str(dst_path),
        ]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        print(f"Extracted BGM: {out_name} ({dst_path.stat().st_size // 1024} KB)")

    # 原版急诊电话铃声 SFX
    phone_dst = SFX_DIR / "phone_ring.wav"
    subprocess.run([
        FFMPEG, "-y", "-ss", "21.3", "-t", "2.6",
        "-i", str(RAW / "BV15CyVz4E2L.audio.m4a"),
        "-af", "volume=0.9,afade=t=in:st=0:d=0.05,afade=t=out:st=2.3:d=0.3",
        "-ac", "1", "-ar", "44100", str(phone_dst),
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    print(f"Extracted SFX: phone_ring.wav ({phone_dst.stat().st_size // 1024} KB)")


def write_wav(path: Path, samples, sr=44100):
    with wave.open(str(path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for s in samples:
            val = max(-1.0, min(1.0, s))
            frames += struct.pack("<h", int(val * 32767))
        wf.writeframes(bytes(frames))


def synth_sfx():
    """合成干净的 UI 与交互提示音效。"""
    sr = 44100

    # 1. ui_click.wav: 清脆短促按键声
    n = int(sr * 0.055)
    samples = []
    for i in range(n):
        t = i / sr
        env = math.exp(-t * 85)
        s = env * (0.5 * math.sin(2 * math.pi * 1100 * t) + 0.3 * math.sin(2 * math.pi * 2200 * t))
        samples.append(s * 0.5)
    write_wav(SFX_DIR / "ui_click.wav", samples, sr)

    # 2. card_flip.wav: 干脆的切页/翻牌提示音
    n = int(sr * 0.14)
    samples = []
    for i in range(n):
        t = i / sr
        freq = 380 + 520 * (t / 0.14)
        env = math.sin(math.pi * t / 0.14) * math.exp(-t * 14)
        samples.append(0.45 * env * math.sin(2 * math.pi * freq * t))
    write_wav(SFX_DIR / "card_flip.wav", samples, sr)

    # 3. clue_reveal.wav: 发现海龟汤关键线索的双音叮咚
    n = int(sr * 0.28)
    samples = []
    for i in range(n):
        t = i / sr
        s = 0.0
        if t < 0.14:
            env = math.exp(-t * 24)
            s += 0.45 * env * math.sin(2 * math.pi * 659.25 * t)
        if t >= 0.08:
            t2 = t - 0.08
            env2 = math.exp(-t2 * 18)
            s += 0.50 * env2 * math.sin(2 * math.pi * 880.0 * t2)
        samples.append(s)
    write_wav(SFX_DIR / "clue_reveal.wav", samples, sr)

    # 4. choice_good.wav: 正确救命决策的明朗三和弦
    notes = [(0.0, 523.25), (0.08, 659.25), (0.16, 783.99)]
    n = int(sr * 0.48)
    samples = [0.0] * n
    for start_t, freq in notes:
        s0 = int(start_t * sr)
        for i in range(s0, n):
            t = (i - s0) / sr
            env = math.exp(-t * 10)
            samples[i] += 0.30 * env * (math.sin(2 * math.pi * freq * t) + 0.25 * math.sin(2 * math.pi * 2 * freq * t))
    write_wav(SFX_DIR / "choice_good.wav", samples, sr)

    # 5. choice_warn.wav: 次优/延误决策的低沉警告双音
    n = int(sr * 0.38)
    samples = []
    for i in range(n):
        t = i / sr
        freq = 330.0 if t < 0.17 else 246.94
        t_local = t if t < 0.17 else t - 0.17
        env = math.exp(-t_local * 14)
        s = 0.45 * env * (math.sin(2 * math.pi * freq * t_local) + 0.3 * math.sin(2 * math.pi * 1.5 * freq * t_local))
        samples.append(s)
    write_wav(SFX_DIR / "choice_warn.wav", samples, sr)

    # 6. choice_fatal.wav: 致命误区的心电监护警报+长鸣
    n = int(sr * 0.95)
    samples = []
    for i in range(n):
        t = i / sr
        if t < 0.14 or (0.20 <= t < 0.34):
            t_loc = t if t < 0.14 else t - 0.20
            env = math.exp(-t_loc * 10)
            s = 0.48 * env * math.sin(2 * math.pi * 980 * t_loc)
        elif t >= 0.42:
            t_loc = t - 0.42
            env = min(1.0, t_loc / 0.03) * math.exp(-t_loc * 2.2)
            s = 0.42 * env * (math.sin(2 * math.pi * 880 * t_loc) + 0.2 * math.sin(2 * math.pi * 110 * t_loc))
        else:
            s = 0.0
        samples.append(s)
    write_wav(SFX_DIR / "choice_fatal.wav", samples, sr)
    print("Synthesized 6 WAV SFX files.")


def build_tiers_config():
    """生成分级映射配置文件 assets/tiers.json。"""
    tiers = [
        {
            "tier": 1,
            "name": "平稳可控",
            "min_score": -10,
            "max_score": 0,
            "card_bg": "#D6F5EA",
            "card_fg": "#0F172A",
            "badge_bg": "#10B981",
            "badge_fg": "#FFFFFF",
            "bgm": "audio/bgm/bgm_tier1_calm.ogg",
            "expr_range": [1, 4],
        },
        {
            "tier": 2,
            "name": "较低危险",
            "min_score": -22,
            "max_score": -11,
            "card_bg": "#FACDAA",
            "card_fg": "#1E293B",
            "badge_bg": "#F59E0B",
            "badge_fg": "#FFFFFF",
            "bgm": "audio/bgm/bgm_tier2_mild.ogg",
            "expr_range": [5, 8],
        },
        {
            "tier": 3,
            "name": "中等危险",
            "min_score": -38,
            "max_score": -23,
            "card_bg": "#C9BBE6",
            "card_fg": "#1E1B4B",
            "badge_bg": "#7C3AED",
            "badge_fg": "#FFFFFF",
            "bgm": "audio/bgm/bgm_tier3_caution.ogg",
            "expr_range": [9, 12],
        },
        {
            "tier": 4,
            "name": "中高危险",
            "min_score": -54,
            "max_score": -39,
            "card_bg": "#7A423A",
            "card_fg": "#FFFFFF",
            "badge_bg": "#DC2626",
            "badge_fg": "#FFFFFF",
            "bgm": "audio/bgm/bgm_tier4_tense.ogg",
            "expr_range": [13, 16],
        },
        {
            "tier": 5,
            "name": "高危急症",
            "min_score": -70,
            "max_score": -55,
            "card_bg": "#9B3E3C",
            "card_fg": "#FFFFFF",
            "badge_bg": "#991B1B",
            "badge_fg": "#FFFFFF",
            "bgm": "audio/bgm/bgm_tier5_high.ogg",
            "expr_range": [17, 20],
        },
        {
            "tier": 6,
            "name": "极高危险",
            "min_score": -85,
            "max_score": -71,
            "card_bg": "#14181E",
            "card_fg": "#F8FAFC",
            "badge_bg": "#EF4444",
            "badge_fg": "#FFFFFF",
            "bgm": "audio/bgm/bgm_tier6_severe.ogg",
            "expr_range": [21, 25],
        },
        {
            "tier": 7,
            "name": "濒危致命",
            "min_score": -99,
            "max_score": -86,
            "card_bg": "#0F1017",
            "card_fg": "#FCA5A5",
            "badge_bg": "#7F1D1D",
            "badge_fg": "#FECACA",
            "bgm": "audio/bgm/bgm_tier7_critical.ogg",
            "expr_range": [26, 30],
        },
        {
            "tier": 8,
            "name": "致命结局",
            "min_score": -100,
            "max_score": -100,
            "card_bg": "#FFFFFF",
            "card_fg": "#111827",
            "badge_bg": "#111827",
            "badge_fg": "#FFFFFF",
            "bgm": "audio/bgm/bgm_tier8_fatal.ogg",
            "expr_range": [31, 32],
        },
    ]
    cfg = {
        "debrief_bgm": "audio/bgm/bgm_debrief_chill.ogg",
        "expression_count": 32,
        "tiers": tiers,
    }
    (ASSETS / "tiers.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {ASSETS / 'tiers.json'}")


if __name__ == "__main__":
    extract_expressions()
    extract_bgm_and_phone()
    synth_sfx()
    build_tiers_config()
    print("ALL PHASE 2 ASSETS BUILT SUCCESSFULLY.")
