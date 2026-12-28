"""
生成干净、高对比度的医学教学示意图（解剖/药理机制/心电图/检验视觉），
供游戏左侧叙事区复刻原作者《假如你今天在……上班》的临床配图体验。
"""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(r"C:\Users\A3ter1sm\.gemini\antigravity\scratch\lifesaver_shift_game\assets\illustrations")
OUT.mkdir(parents=True, exist_ok=True)


def get_font(size: int, bold: bool = False):
    candidates = [
        r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
    ]
    for p in candidates:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def draw_triple_whammy():
    """药理机制图：肾小球‘三重打击’（NSAID 缩入球 + ACEI/ARB 扩出球 + 利尿剂脱水）。"""
    im = Image.new("RGB", (640, 260), "#0F172A")
    d = ImageDraw.Draw(im)
    f_title = get_font(17, True)
    f_sub = get_font(13, True)
    f_sm = get_font(12)

    d.text((18, 12), "药理机制图：肾小球“三重打击 (Triple Whammy)”致急性肾衰", fill="#38BDF8", font=f_title)

    # 入球小动脉（收缩变窄）
    d.rounded_rectangle((30, 95, 225, 130), radius=10, fill="#DC2626")
    d.text((42, 103), "入球小动脉 剧烈收缩!", fill="#FFFFFF", font=f_sub)
    d.text((32, 65), "① 布洛芬/双氯芬酸 (NSAIDs)", fill="#FCA5A5", font=f_sub)
    d.text((32, 138), "抑制前列腺素 → 进水口卡死", fill="#CBD5E1", font=f_sm)

    # 肾小球毛细血管团（压力骤降）
    d.ellipse((245, 62, 395, 172), fill="#1E293B", outline="#F59E0B", width=4)
    d.text((284, 92), "肾小球", fill="#FDE68A", font=f_title)
    d.text((262, 120), "滤过压断崖暴跌!", fill="#F87171", font=f_sub)

    # 出球小动脉（扩张失压）
    d.rounded_rectangle((415, 86, 610, 142), radius=12, fill="#0284C7")
    d.text((428, 104), "出球小动脉 扩张泄压!", fill="#FFFFFF", font=f_sub)
    d.text((415, 58), "② 普利 / 沙坦 (ACEI/ARB)", fill="#7DD3FC", font=f_sub)
    d.text((415, 148), "阻断血管紧张素II → 出水口大开", fill="#CBD5E1", font=f_sm)

    # 底部③ 利尿剂
    d.rounded_rectangle((110, 198, 530, 242), radius=8, fill="#7C2D12", outline="#FB923C", width=2)
    d.text((130, 210), "③ 叠加利尿剂 (氢氯噻嗪/呋塞米) → 血容量不足 + 进少出多 = 急性肾衰！", fill="#FFEDD5", font=f_sub)

    im.save(OUT / "triple_whammy_kidney.png")


def draw_hyperkalemia_ecg():
    """心电图演变图：致命高钾血症（帐篷状高尖 T 波 → QRS 增宽 → 室颤正弦波）。"""
    im = Image.new("RGB", (640, 240), "#FFF5F5")
    d = ImageDraw.Draw(im)
    f_title = get_font(16, True)
    f_sub = get_font(12, True)

    # 浅红心电图网格
    for x in range(0, 640, 16):
        d.line([(x, 38), (x, 210)], fill="#FECACA", width=1)
    for y in range(38, 210, 16):
        d.line([(0, y), (640, y)], fill="#FECACA", width=1)

    d.rectangle((0, 0, 640, 38), fill="#0F172A")
    d.text((16, 9), "高钾血症心电图致命演变（K+ 5.8 → 7.4 → >8.0 mmol/L）", fill="#F87171", font=f_title)

    # 段1：高尖帐篷 T 波
    base = 145
    pts1 = [
        (20, base), (45, base), (52, base - 10), (60, base), (72, base),
        (78, base + 8), (85, base - 58), (92, base + 14), (100, base),
        (115, base), (132, base - 52), (148, base), (195, base)
    ]
    d.line(pts1, fill="#111827", width=3)
    d.text((35, 184), "K+ 6.0: 高尖帐篷 T 波", fill="#B91C1C", font=f_sub)

    # 段2：P波消失 + QRS 宽大畸形
    pts2 = [
        (215, base), (240, base), (255, base + 12), (272, base - 55),
        (296, base + 22), (318, base - 46), (345, base), (395, base)
    ]
    d.line(pts2, fill="#991B1B", width=3)
    d.text((225, 184), "K+ 7.4: P波消失 · QRS增宽", fill="#991B1B", font=f_sub)

    # 段3：濒死正弦波
    pts3 = []
    for i in range(210):
        x = 415 + i
        y = int(base - 42 * math.sin(i * 0.095))
        pts3.append((x, y))
    d.line(pts3, fill="#DC2626", width=4)
    d.text((435, 184), "K+ >8.0: 正弦波 → 室颤骤停!", fill="#DC2626", font=f_sub)

    d.rectangle((0, 210, 640, 240), fill="#1E293B")
    d.text((16, 217), "急诊第一针：静脉推注 10% 葡萄糖酸钙（稳心肌膜），同步胰岛素+糖/降钾排钾！", fill="#A7F3D0", font=f_sub)
    im.save(OUT / "hyperkalemia_ecg.png")


def draw_aortic_dissection():
    """解剖示意图：Stanford A 型主动脉夹层累及右冠口（伪装下壁心梗）。"""
    im = Image.new("RGB", (640, 250), "#0F172A")
    d = ImageDraw.Draw(im)
    f_title = get_font(16, True)
    f_sub = get_font(12, True)

    d.text((16, 12), "解剖示意图：Stanford A 型主动脉夹层伪装下壁心梗机制", fill="#38BDF8", font=f_title)

    # 主动脉弓外形
    d.arc((110, 55, 360, 230), 180, 360, fill="#EF4444", width=36)
    # 假腔撕裂内膜片
    d.arc((122, 68, 348, 218), 185, 350, fill="#FDE047", width=4)
    # 头臂干与左锁骨下动脉分支
    d.line([(185, 65), (185, 35)], fill="#EF4444", width=12)
    d.line([(235, 58), (235, 35)], fill="#EF4444", width=10)
    d.line([(285, 65), (285, 35)], fill="#64748B", width=10)

    # 标注
    d.text((15, 68), "右臂 BP 196/108", fill="#FCA5A5", font=f_sub)
    d.text((310, 44), "左锁骨下动脉受压 → 左臂 148/82!", fill="#FDE047", font=f_sub)
    d.text((370, 92), "★ 内膜撕裂片 (黄色) 逆行累及", fill="#F8FAFC", font=f_sub)
    d.text((370, 114), "   右冠状动脉开口 → 心电图下壁抬高!", fill="#FCA5A5", font=f_sub)
    d.rounded_rectangle((370, 148, 622, 224), radius=8, fill="#7F1D1D", outline="#EF4444", width=2)
    d.text((382, 158), "⚠ 致命陷阱：若误当心梗给", fill="#FEF2F2", font=f_sub)
    d.text((382, 180), "阿司匹林/肝素/溶栓 → 破入心包", fill="#FECACA", font=f_sub)
    d.text((382, 202), "瞬间心包压塞毙命！", fill="#FDE047", font=f_sub)

    im.save(OUT / "aortic_dissection_map.png")


def draw_chylomicron_blood():
    """检验视觉图：高甘油三酯血症（TG >20 mmol/L）抽出的‘乳糜血’试管对比。"""
    im = Image.new("RGB", (640, 230), "#0F172A")
    d = ImageDraw.Draw(im)
    f_title = get_font(16, True)
    f_sub = get_font(13, True)
    f_sm = get_font(12)

    d.text((16, 12), "检验视觉图：重症高脂血症性急性胰腺炎 — 静置“乳糜血”对比", fill="#38BDF8", font=f_title)

    # 正常试管
    d.rounded_rectangle((90, 58, 150, 195), radius=18, fill="#991B1B", outline="#94A3B8", width=3)
    d.rectangle((93, 62, 147, 122), fill="#FDE68A")  # 清亮淡黄血清
    d.text((55, 202), "正常血：清亮淡黄血清", fill="#CBD5E1", font=f_sm)

    # 乳糜血试管
    d.rounded_rectangle((280, 58, 340, 195), radius=18, fill="#991B1B", outline="#F87171", width=3)
    d.rectangle((283, 62, 337, 130), fill="#FFFBEB")  # 浓稠牛奶白油脂层
    d.text((238, 202), "乳糜血：厚层牛奶状油脂!", fill="#FCA5A5", font=f_sub)

    # 右侧说明
    d.rounded_rectangle((390, 62, 620, 190), radius=8, fill="#1E293B", outline="#F59E0B", width=2)
    d.text((404, 74), "TG > 11.3~20+ mmol/L", fill="#FDE047", font=f_sub)
    d.text((404, 102), "• 游离脂肪酸疯狂灼烧胰腺", fill="#F8FAFC", font=f_sm)
    d.text((404, 126), "• 极易爆发休克 + ARDS", fill="#F8FAFC", font=f_sm)
    d.text((404, 150), "• 急诊：禁食水+补液+胰岛素", fill="#A7F3D0", font=f_sm)
    d.text((404, 168), "  泵/血浆置换快速降脂!", fill="#A7F3D0", font=f_sm)

    im.save(OUT / "chylomicron_pancreatitis.png")


def draw_epidural_ct():
    """影像示意图：颞部硬膜外血肿经典‘双凸透镜/梭形’高密度影 + 中线移位。"""
    im = Image.new("RGB", (640, 240), "#09090D")
    d = ImageDraw.Draw(im)
    f_title = get_font(16, True)
    f_sub = get_font(12, True)

    d.text((16, 12), "头颅 CT 示意图：急性硬膜外血肿（脑膜中动脉破裂 · 梭形高密度）", fill="#38BDF8", font=f_title)

    # 颅骨外圈
    d.ellipse((95, 48, 265, 222), fill="#1F2937", outline="#E5E7EB", width=6)
    # 偏移的中线（向左侧弯）
    d.arc((155, 58, 210, 212), 90, 270, fill="#60A5FA", width=3)
    # 右侧经典双凸透镜/梭形高密度血肿
    d.chord((210, 72, 262, 186), 270, 90, fill="#F8FAFC", outline="#EF4444", width=2)
    d.pieslice((215, 76, 260, 182), 270, 90, fill="#F8FAFC")

    d.text((295, 65), "① 经典“双凸透镜（梭形）”白色高密度血肿", fill="#F8FAFC", font=f_sub)
    d.text((295, 95), "② 蓝色中线被高压血肿推向对侧 → 脑疝形成!", fill="#93C5FD", font=f_sub)
    d.text((295, 125), "③ 警惕“中间清醒期”：撞头后短暂清醒谈笑", fill="#FDE047", font=f_sub)
    d.text((295, 148), "   数小时后突然头痛喷射呕吐 + 同侧瞳孔散大！", fill="#FCA5A5", font=f_sub)
    d.text((295, 186), "→ 唯一救命：分秒必争急诊头颅 CT + 开颅减压", fill="#A7F3D0", font=f_sub)

    im.save(OUT / "epidural_ct_diagram.png")


if __name__ == "__main__":
    draw_triple_whammy()
    draw_hyperkalemia_ecg()
    draw_aortic_dissection()
    draw_chylomicron_blood()
    draw_epidural_ct()
    print("Generated 5 clinical illustrations in", OUT)
