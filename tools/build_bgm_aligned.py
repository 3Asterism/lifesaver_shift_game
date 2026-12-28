"""
从已下载的 3 期 Ryuvanha 原视频干净音轨中，按逐帧核对的分值与 32 级表情光谱，
精确提取 21 首对齐的危险度 BGM + 1 首交班舒缓 BGM（共 22 首）。

特性：
- 每一首均严格对应原视频中该分值/表情编号出现的真实原曲（包含真正的 -100 遗照死亡曲）。
- 自动执行 EBU R128 响度归一化（-16 LUFS），切换卡片时音量平滑一致、不突兀。
- 对较短原片段自动做平滑交叉淡化拼接（acrossfade），生成 30-45 秒无局促感循环轨。
- 同步刷新 assets/tiers.json 中的 expression_bgm (1..32) 精确映射表。
"""
import json
import subprocess
import tempfile
from pathlib import Path
import imageio_ffmpeg

ROOT = Path(r"C:\Users\A3ter1sm\.gemini\antigravity\scratch\lifesaver_shift_game")
RAW = ROOT / "assets_raw"
BGM_DIR = ROOT / "assets" / "audio" / "bgm"
TIERS_PATH = ROOT / "assets" / "tiers.json"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

BGM_DIR.mkdir(parents=True, exist_ok=True)

# 逐帧核对的原视频 (输出文件名, 源音频, 起始秒, 截取时长秒, 对应表情/分值说明)
TRACKS = [
    # 01-08: 平稳/术后恢复
    ("bgm_e01_06_serene.ogg",     "BV18H1ZzVELX.audio.m4a", 676.5, 13.0, "#01-#06 (0..-5) 平稳治愈"),
    ("bgm_e07_08_recover.ogg",    "BV18H1ZzVELX.audio.m4a", 638.5, 24.0, "#07-#08 (-6..-8) 轻快恢复"),
    # 09-12: 较低难度
    ("bgm_e09_12_mild.ogg",       "BV15CyVz4E2L.audio.m4a",   6.5, 14.5, "#09-#12 (-9..-15) 轻度警觉"),
    # 13-16: 中等难度（蓝魔 / 紫魔）
    ("bgm_e13_14_blue.ogg",       "BV18H1ZzVELX.audio.m4a",  10.0, 35.0, "#13-#14 (-16..-22) 悬疑蓝魔"),
    ("bgm_e15_16_purple.ogg",     "BV18H1ZzVELX.audio.m4a",  47.0, 14.5, "#15-#16 (-23..-29) 隐忧紫魔"),
    # 17-19: 中高难度（红魔 / 尖角红魔 / 白鬃恶魔）
    ("bgm_e17_red.ogg",           "BV19L1qzdETc.audio.m4a", 141.0, 14.5, "#17 (-30..-33) 初红警示"),
    ("bgm_e18_chest.ogg",         "BV15CyVz4E2L.audio.m4a",  25.0, 28.0, "#18 (-34..-40) 尖角红魔"),
    ("bgm_e19_hyponat.ogg",       "BV18H1ZzVELX.audio.m4a",  63.0, 38.0, "#19 (-41..-45) 白鬃暗涌"),
    # 20-21: 高难度（暗红 / 烈焰恶魔）
    ("bgm_e20_edema.ogg",         "BV15CyVz4E2L.audio.m4a",  93.0, 16.5, "#20 (-46..-50) 急性高危"),
    ("bgm_e21_flame.ogg",         "BV18H1ZzVELX.audio.m4a", 103.0, 34.0, "#21 (-51..-58) 烈焰压迫"),
    # 22-24: 很高难度（蓝焰 / 红焰 / 张力危象）
    ("bgm_e22_blueflame.ogg",     "BV15CyVz4E2L.audio.m4a",  63.0, 16.5, "#22 (-59..-62) 蓝焰阻滞"),
    ("bgm_e23_redflame.ogg",      "BV15CyVz4E2L.audio.m4a", 123.0, 16.5, "#23 (-63..-70) 红焰失代偿"),
    ("bgm_e24_pneumo.ogg",        "BV19L1qzdETc.audio.m4a", 179.0, 12.5, "#24 (-71..-74) 极危边缘"),
    # 25-26: 极高难度（黑底白齿 / 纯黑呲牙）
    ("bgm_e25_coma.ogg",          "BV18H1ZzVELX.audio.m4a", 187.0, 40.0, "#25 (-75..-79) 黑底血眼"),
    ("bgm_e26_dissection.ogg",    "BV15CyVz4E2L.audio.m4a", 191.0, 20.5, "#26 (-80..-85) 纯黑呲牙"),
    # 27-29: 濒危急症（纯黑红眼 / 灰圆眼 / 白圆眼脑疝）
    ("bgm_e27_redeye.ogg",        "BV18H1ZzVELX.audio.m4a", 482.5,  9.0, "#27 (-86..-88) 纯黑红眼"),
    ("bgm_e28_tamponade.ogg",     "BV15CyVz4E2L.audio.m4a", 259.0, 12.5, "#28 (-89..-91) 灰圆压塞"),
    ("bgm_e29_herniation.ogg",    "BV18H1ZzVELX.audio.m4a", 493.0, 28.0, "#29 (-92..-95) 白圆脑疝"),
    # 30-31: 鬼门关（暗蓝虚空 / Trollge）
    ("bgm_e30_abyss.ogg",         "BV18H1ZzVELX.audio.m4a", 595.0, 22.0, "#30 (-96..-97) 虚空室颤"),
    ("bgm_e31_trollge.ogg",       "BV19L1qzdETc.audio.m4a", 171.0,  7.0, "#31 (-98..-99) 窒息鬼门关"),
    # 32: -100 双死亡结局原曲池（每次触发临床死亡时随机播放其一）
    ("bgm_e32_death100.ogg",      "BV15CyVz4E2L.audio.m4a", 213.0, 20.5, "#32 (-100) 临床死亡遗照 A（心内左室破裂原曲）"),
    ("bgm_e32_death_piano.ogg",   "BV18H1ZzVELX.audio.m4a", 532.0, 14.0, "#32 (-100) 临床死亡遗照 B（神外悲怆缓慢钢琴）"),
]

# 兼容旧键名的别名映射（保证外部题库若写了 bgm_override 仍完全有效）
LEGACY_ALIASES = {
    "bgm_tier1_calm.ogg":     "bgm_e07_08_recover.ogg",
    "bgm_tier2_mild.ogg":     "bgm_e09_12_mild.ogg",
    "bgm_tier3_caution.ogg":  "bgm_e13_14_blue.ogg",
    "bgm_tier3b_mystery.ogg": "bgm_e18_chest.ogg",
    "bgm_tier4_tense.ogg":    "bgm_e21_flame.ogg",
    "bgm_tier5_high.ogg":     "bgm_e23_redflame.ogg",
    "bgm_tier6_severe.ogg":   "bgm_e25_coma.ogg",
    "bgm_tier7_critical.ogg": "bgm_e29_herniation.ogg",
    "bgm_tier9_abyss.ogg":    "bgm_e30_abyss.ogg",
    "bgm_tier8_fatal.ogg":    "bgm_e32_death100.ogg",
}


def build_seamless_ogg(src_path: Path, ss: float, dur: float, dst_path: Path, target_min_sec: float = 32.0):
    """截取原片段、响度归一化，并在时长不足 target_min_sec 时做平滑交叉淡化拼接。"""
    with tempfile.TemporaryDirectory() as td:
        base_wav = Path(td) / "base.wav"
        # 1. 截取并做平滑淡入淡出 + 响度归一化到 -16 LUFS
        subprocess.run([
            FFMPEG, "-y", "-ss", f"{ss:.2f}", "-t", f"{dur:.2f}",
            "-i", str(src_path),
            "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
            "-ac", "2", "-ar", "44100",
            str(base_wav),
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

        # 2. 若短于 target_min_sec，则用 acrossfade 平滑循环拼接至 >= 32 秒
        if dur >= target_min_sec - 2.0:
            fade_out = max(1.0, dur - 0.8)
            subprocess.run([
                FFMPEG, "-y", "-i", str(base_wav),
                "-af", f"afade=t=in:st=0:d=0.4,afade=t=out:st={fade_out:.2f}:d=0.8",
                "-c:a", "libvorbis", "-q:a", "5",
                str(dst_path),
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        else:
            xf = min(1.4, dur * 0.22)
            eff = max(1.0, dur - xf)
            repeats = max(2, int((target_min_sec - xf) / eff) + 1)
            repeats = min(repeats, 6)
            inputs = []
            for _ in range(repeats):
                inputs += ["-i", str(base_wav)]
            fc_parts = []
            prev = "[0:a]"
            for i in range(1, repeats):
                out_lbl = f"[m{i}]" if i < repeats - 1 else "[merged]"
                fc_parts.append(f"{prev}[{i}:a]acrossfade=d={xf:.2f}:c1=tri:c2=tri{out_lbl}")
                prev = out_lbl
            total_est = dur + (repeats - 1) * eff
            fade_out = max(1.0, total_est - 0.8)
            fc_parts.append(f"[merged]afade=t=in:st=0:d=0.4,afade=t=out:st={fade_out:.2f}:d=0.8[out]")
            subprocess.run([
                FFMPEG, "-y", *inputs,
                "-filter_complex", ";".join(fc_parts),
                "-map", "[out]",
                "-c:a", "libvorbis", "-q:a", "5",
                str(dst_path),
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)


def update_tiers_json():
    cfg = json.loads(TIERS_PATH.read_text(encoding="utf-8"))
    cfg["version"] = "2.1"

    # 32 级表情逐一精确映射到原视频对应 BGM
    expr_bgm = {}
    for e in range(1, 7):
        expr_bgm[str(e)] = "audio/bgm/bgm_e01_06_serene.ogg"
    for e in (7, 8):
        expr_bgm[str(e)] = "audio/bgm/bgm_e07_08_recover.ogg"
    for e in (9, 10, 11, 12):
        expr_bgm[str(e)] = "audio/bgm/bgm_e09_12_mild.ogg"
    for e in (13, 14):
        expr_bgm[str(e)] = "audio/bgm/bgm_e13_14_blue.ogg"
    for e in (15, 16):
        expr_bgm[str(e)] = "audio/bgm/bgm_e15_16_purple.ogg"
    expr_bgm["17"] = "audio/bgm/bgm_e17_red.ogg"
    expr_bgm["18"] = "audio/bgm/bgm_e18_chest.ogg"
    expr_bgm["19"] = "audio/bgm/bgm_e19_hyponat.ogg"
    expr_bgm["20"] = "audio/bgm/bgm_e20_edema.ogg"
    expr_bgm["21"] = "audio/bgm/bgm_e21_flame.ogg"
    expr_bgm["22"] = "audio/bgm/bgm_e22_blueflame.ogg"
    expr_bgm["23"] = "audio/bgm/bgm_e23_redflame.ogg"
    expr_bgm["24"] = "audio/bgm/bgm_e24_pneumo.ogg"
    expr_bgm["25"] = "audio/bgm/bgm_e25_coma.ogg"
    expr_bgm["26"] = "audio/bgm/bgm_e26_dissection.ogg"
    expr_bgm["27"] = "audio/bgm/bgm_e27_redeye.ogg"
    expr_bgm["28"] = "audio/bgm/bgm_e28_tamponade.ogg"
    expr_bgm["29"] = "audio/bgm/bgm_e29_herniation.ogg"
    expr_bgm["30"] = "audio/bgm/bgm_e30_abyss.ogg"
    expr_bgm["31"] = "audio/bgm/bgm_e31_trollge.ogg"
    expr_bgm["32"] = [
        "audio/bgm/bgm_e32_death100.ogg",
        "audio/bgm/bgm_e32_death_piano.ogg",
    ]

    cfg["expression_bgm"] = expr_bgm
    TIERS_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Updated {TIERS_PATH} with 32-expression BGM mapping.")


def main():
    for out_name, src_name, ss, dur, desc in TRACKS:
        dst = BGM_DIR / out_name
        build_seamless_ogg(RAW / src_name, ss, dur, dst)
        print(f"[OK] {out_name:26s} ({dst.stat().st_size // 1024:4d} KB) <- {desc}")

    # 同步刷新旧别名文件，保障向后兼容
    import shutil
    for legacy, target in LEGACY_ALIASES.items():
        shutil.copy2(BGM_DIR / target, BGM_DIR / legacy)
    print(f"Synced {len(LEGACY_ALIASES)} legacy BGM aliases.")

    update_tiers_json()


if __name__ == "__main__":
    main()
