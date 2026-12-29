"""
题库校验与扩题模板工具（v3：全量字段 + 资源路径 + 反稻草人 + 等长冷静选项质检）。
用法：
  python tools/validate_pack.py data/packs/lifesaver_basics.json
  python tools/validate_pack.py --all
  python tools/validate_pack.py --template data/packs/my_new_pack.json --difficulty medium
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

REQUIRED_PACK_KEYS = ["pack_id", "title", "subtitle", "shift_label", "zones", "cases"]
REQUIRED_CASE_KEYS = [
    "id", "slot_label", "zone", "time_str", "scene", "person",
    "opening_quote", "soup_surface", "initial_title",
    "initial_summary", "stages", "debrief",
]
VALID_GRADES = {"best", "suboptimal", "fatal"}
VALID_DIFFICULTIES = {"easy", "medium", "hard"}
WEAK_PHRASES = (
    "以为是", "以为", "觉得没事", "觉得", "睡一觉", "不用管", "肯定没事", "先回家", "观察看看",
    "死死", "狠狠", "狂输", "猛砸", "使劲", "拼命", "强行", "胡乱", "直接泡", "直接埋",
)
CLUE_SPOILER_WORDS = ("【", "必须", "严禁", "首选", "特效", "高度疑似", "高度怀疑", "明确诊断", "属于致命", "铁律", "指南", "禁忌")
BG_SPOILER_WORDS = ("【", "名例", "陷阱", "伏笔", "死穴", "致命误区", "经典悲剧", "惨剧", "铁律", "禁忌")


def load_rules():
    rules_path = ASSETS / "severity_rules.json"
    sev_keys, red_flags = set(), set()
    if rules_path.exists():
        data = json.loads(rules_path.read_text(encoding="utf-8"))
        sev_keys = set(data.get("severity_presets", {}).keys())
        red_flags = set(data.get("red_flag_floors", {}).keys())
    tiers_path = ASSETS / "tiers.json"
    outcome_keys = set()
    if tiers_path.exists():
        tdata = json.loads(tiers_path.read_text(encoding="utf-8"))
        outcome_keys = set(tdata.get("outcomes", {}).keys())
    return sev_keys, red_flags, outcome_keys


def load_scene_taxonomy():
    """读取展示场景/区域分类（可选字段 scene_key / zone_key 校验用）。"""
    path = ASSETS / "scene_taxonomy.json"
    if not path.exists():
        return set(), {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return set(), {}
    scene_ids = set()
    zone_to_scene = {}
    for scene in data.get("scenes", []):
        sid = scene.get("id")
        if sid:
            scene_ids.add(sid)
        for zone in scene.get("zones", []):
            zid = zone.get("id")
            if sid and zid:
                zone_to_scene[zid] = sid
    return scene_ids, zone_to_scene


def _check_override_and_asset(prefix: str, obj: dict, errors: list[str]):
    if obj.get("expression_override") is not None:
        eo = obj["expression_override"]
        if not isinstance(eo, int) or not (1 <= eo <= 32):
            errors.append(f"{prefix}: expression_override 必须是 1..32 的整数，当前={eo}")
    if obj.get("bgm_override"):
        if not (ASSETS / obj["bgm_override"]).exists():
            errors.append(f"{prefix}: bgm_override 文件不存在 -> assets/{obj['bgm_override']}")
    if obj.get("illustration"):
        if not (ASSETS / obj["illustration"]).exists():
            errors.append(f"{prefix}: illustration 文件不存在 -> assets/{obj['illustration']}")


def validate_pack(path: Path, show_warnings: bool = True) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    valid_sev_keys, valid_red_flags, valid_outcomes = load_rules()
    valid_scene_keys, zone_to_scene = load_scene_taxonomy()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        return [f"JSON 解析失败: {e}"], []

    for k in REQUIRED_PACK_KEYS:
        if k not in data:
            errors.append(f"缺少顶层字段: {k}")
    if errors:
        return errors, warnings

    p_diff = data.get("difficulty", "easy")
    if p_diff not in VALID_DIFFICULTIES:
        errors.append(f"顶层 difficulty 非法: '{p_diff}'（应为 {VALID_DIFFICULTIES}）")

    zone_ids = {z["id"] for z in data["zones"]}
    seen_ids = set()

    for idx, c in enumerate(data["cases"], start=1):
        prefix = f"cases[{idx}] ({c.get('id', '?')})"
        for k in REQUIRED_CASE_KEYS:
            if k not in c:
                errors.append(f"{prefix}: 缺少字段 {k}")
        if c.get("id") in seen_ids:
            errors.append(f"{prefix}: id 重复")
        seen_ids.add(c.get("id"))

        if c.get("zone") not in zone_ids:
            errors.append(f"{prefix}: zone '{c.get('zone')}' 未在 zones 中定义")

        c_diff = c.get("difficulty", p_diff)
        if c_diff not in VALID_DIFFICULTIES:
            errors.append(f"{prefix}: difficulty 非法 '{c_diff}'")

        # 可选：统一展示场景/区域精确覆盖字段（不填时由 src/scene_taxonomy.py 自动归类）
        scene_key = c.get("scene_key")
        zone_key = c.get("zone_key")
        if scene_key is not None and valid_scene_keys and scene_key not in valid_scene_keys:
            errors.append(f"{prefix}: 未知 scene_key '{scene_key}'")
        if zone_key is not None:
            if zone_to_scene and zone_key not in zone_to_scene:
                errors.append(f"{prefix}: 未知 zone_key '{zone_key}'")
            elif scene_key is not None and zone_to_scene.get(zone_key) != scene_key:
                errors.append(
                    f"{prefix}: zone_key '{zone_key}' 不属于 scene_key '{scene_key}'"
                )

        has_score = c.get("initial_score") is not None
        has_sev = c.get("initial_severity_key") is not None
        if not has_score and not has_sev:
            errors.append(f"{prefix}: 必须提供 initial_score 或 initial_severity_key 之一")
        if has_score:
            init_score = c["initial_score"]
            if not isinstance(init_score, int) or not (-100 <= init_score <= 0):
                errors.append(f"{prefix}: initial_score 必须是 -100..0 的整数，当前={init_score}")
        if has_sev and valid_sev_keys and c["initial_severity_key"] not in valid_sev_keys:
            errors.append(f"{prefix}: 未知 initial_severity_key '{c['initial_severity_key']}'")

        _check_override_and_asset(prefix, c, errors)
        bg_txt = c.get("background_story", "")
        for bw in BG_SPOILER_WORDS:
            if bw in bg_txt:
                warnings.append(f"{prefix}.background_story 含上帝视角剧透词 '{bw}'，请改为纯客观病史记录")
                break
        for rf in c.get("initial_red_flags", []):
            if valid_red_flags and rf not in valid_red_flags:
                errors.append(f"{prefix}: 未知 initial_red_flag '{rf}'")

        clues = c.get("clues", [])
        stage_clues_all = [cl for st in c.get("stages", []) for cl in st.get("clues", [])]
        total_clues = list(clues) + stage_clues_all
        if len(total_clues) < 2:
            errors.append(f"{prefix}: case.clues 与 stages[].clues 合计至少包含 2 条海龟汤线索")
        for ci, cl in enumerate(total_clues):
            for ck in ("label", "detail"):
                if ck not in cl:
                    errors.append(f"{prefix}.clues[{ci}]: 缺少 {ck}")
            if cl.get("target_severity_key") and valid_sev_keys and cl["target_severity_key"] not in valid_sev_keys:
                errors.append(f"{prefix}.clues[{ci}]: 未知 target_severity_key '{cl['target_severity_key']}'")
            for rf in cl.get("red_flags", []):
                if valid_red_flags and rf not in valid_red_flags:
                    errors.append(f"{prefix}.clues[{ci}]: 未知 clue red_flag '{rf}'")
            _check_override_and_asset(f"{prefix}.clues[{ci}]", cl, errors)
            detail_txt = cl.get("detail", "")
            for sw in CLUE_SPOILER_WORDS:
                if sw in detail_txt:
                    warnings.append(f"{prefix}.clues[{ci}] 线索含透题/提前科普词 '{sw}'，请改为纯客观体征回报")
                    break

        stages = c.get("stages", [])
        if not isinstance(stages, list) or len(stages) < 1:
            errors.append(f"{prefix}: stages 至少包含 1 个决策阶段")
        for si, st in enumerate(stages):
            _check_override_and_asset(f"{prefix}.stages[{si}]", st, errors)
            if "prompt" not in st or "choices" not in st:
                errors.append(f"{prefix}.stages[{si}]: 缺少 prompt 或 choices")
                continue
            grades = []
            best_lens, wrong_lens = [], []
            for chi, ch in enumerate(st["choices"]):
                for chk in ("text", "grade", "feedback", "new_status", "new_summary"):
                    if chk not in ch:
                        errors.append(f"{prefix}.stages[{si}].choices[{chi}]: 缺少 {chk}")
                g = ch.get("grade")
                if g not in VALID_GRADES:
                    errors.append(f"{prefix}.stages[{si}].choices[{chi}]: 非法 grade '{g}'")
                if ch.get("target_severity_key") and valid_sev_keys and ch["target_severity_key"] not in valid_sev_keys:
                    errors.append(f"{prefix}.stages[{si}].choices[{chi}]: 未知 target_severity_key")
                outcome = ch.get("outcome")
                if outcome is not None:
                    if valid_outcomes and outcome not in valid_outcomes:
                        errors.append(f"{prefix}.stages[{si}].choices[{chi}]: 未知 outcome '{outcome}'")
                    if g == "best":
                        errors.append(f"{prefix}.stages[{si}].choices[{chi}]: grade='best' 不能配置 outcome='{outcome}'")
                    if ch.get("target_severity_key") == "fatal":
                        errors.append(f"{prefix}.stages[{si}].choices[{chi}]: target_severity_key='fatal' 与 outcome='{outcome}' 互斥")
                    if not (ch.get("prognosis_summary") or "").strip():
                        warnings.append(f"{prefix}.stages[{si}].choices[{chi}]: 配置了 outcome='{outcome}' 但缺少 prognosis_summary 不可逆转归说明")
                for rf in ch.get("red_flags", []):
                    if valid_red_flags and rf not in valid_red_flags:
                        errors.append(f"{prefix}.stages[{si}].choices[{chi}]: 未知 choice red_flag '{rf}'")
                _check_override_and_asset(f"{prefix}.stages[{si}].choices[{chi}]", ch, errors)
                grades.append(g)

                txt = ch.get("text", "")
                if "！" in txt or "!" in txt or "【" in txt:
                    warnings.append(f"{prefix}.stages[{si}].choices[{chi}] 含感叹号或方括号（易暴露情绪与答案）")
                if g == "best":
                    best_lens.append(len(txt))
                else:
                    wrong_lens.append(len(txt))
                    for wp in WEAK_PHRASES:
                        if wp in txt:
                            warnings.append(f"{prefix}.stages[{si}].choices[{chi}] 含弱干扰词 '{wp}'")
                            break
            if "best" not in grades:
                errors.append(f"{prefix}.stages[{si}]: 必须至少包含一个 grade='best' 的正确救命选项")
            if best_lens and wrong_lens and max(best_lens) > max(wrong_lens) * 1.35:
                warnings.append(
                    f"{prefix}.stages[{si}] 正确项({max(best_lens)}字) 显著长于最长干扰项({max(wrong_lens)}字)"
                )

        deb = c.get("debrief", {})
        for dk in ("diagnosis", "tagline", "myth_buster", "call_120_script", "guideline_ref"):
            if not deb.get(dk):
                errors.append(f"{prefix}.debrief: 缺少 {dk}")

    if show_warnings and warnings:
        for w in warnings[:15]:
            print(f"  [WARN] {w}")
        if len(warnings) > 15:
            print(f"  [WARN] ... 另有 {len(warnings) - 15} 条质量优化提示")
    return errors, warnings


def main():
    parser = argparse.ArgumentParser(description="校验普通人救命海龟汤题库 JSON（v3）")
    parser.add_argument("target", nargs="?", help="题库 JSON 文件路径")
    parser.add_argument("--all", action="store_true", help="校验 data/packs/ 下全部题库")
    args = parser.parse_args()

    if args.all:
        packs = sorted((ROOT / "data" / "packs").glob("*.json"))
        failed = False
        total_cases, total_warns = 0, 0
        for p in packs:
            errs, warns = validate_pack(p, show_warnings=False)
            total_warns += len(warns)
            if errs:
                failed = True
                print(f"[FAIL] {p.name}:")
                for e in errs:
                    print("  -", e)
            else:
                data = json.loads(p.read_text(encoding="utf-8"))
                total_cases += len(data["cases"])
                print(f"[OK] {p.name:34s} ({data.get('difficulty','easy'):6s}) — {len(data['cases']):2d} 题 | 质量提示: {len(warns)}")
        print(f"TOTAL: {len(packs)} packs, {total_cases} cases, {total_warns} style warnings.")
        sys.exit(1 if failed else 0)

    if not args.target:
        parser.error("请提供目标文件路径或使用 --all")

    p = Path(args.target)
    errs, warns = validate_pack(p, show_warnings=True)
    if errs:
        print(f"[FAIL] {p} 发现 {len(errs)} 个错误：")
        for e in errs:
            print("  -", e)
        sys.exit(1)
    data = json.loads(p.read_text(encoding="utf-8"))
    print(f"[OK] {p.name} 校验通过！共 {len(data['cases'])} 道题，质量提示 {len(warns)} 条。")


if __name__ == "__main__":
    main()
