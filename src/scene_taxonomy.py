# -*- coding: utf-8 -*-
"""场景与区域统一分类。

玩家看到的“场景”（页面下拉框）按真实医疗场所合并为 4 类：
- 门诊与社区医疗
- 急诊与抢救
- 住院病房与手术室
- 院外与特殊环境

“区域”（右侧看板分区）来自 assets/scene_taxonomy.json，按真实科室/地点命名。
本模块只做“源题库 -> 展示场景”的只读归类，不修改 data/packs/*.json，
因此其他 agent 继续往 data/packs/ 追加新题时无需改动本模块即可自动归类。
"""
from __future__ import annotations

import json
import re
import sys
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .models import CaseData, PackData, ZoneSpec


def _resolve_root() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent.parent


ROOT = _resolve_root()
TAXONOMY_PATH = ROOT / "assets" / "scene_taxonomy.json"

# 说明：这里用“地点词”而不是“题材词”分类。
EMERGENCY_WORDS = (
    "急诊", "抢救室", "抢救区", "抢救", "留观", "分诊", "胸痛中心", "卒中中心",
    "院前", "救护车", "急救车", "120",
)
INPATIENT_WORDS = (
    "病房", "住院", "ICU", "重症监护", "手术室", "麻醉", "恢复室", "产房",
    "观察室", "透析室", "病区", "住院部", "术后", "会诊",
)
OUTPATIENT_WORDS = (
    "门诊", "体检", "健康管理", "咨询", "药房", "校医院", "医务室", "社区医院",
    "社区卫生", "诊所", "检验", "影像", "放射", "内镜", "候诊", "接种", "疫苗",
    "发热门诊", "抗凝门诊", "专病门诊", "筛查门诊", "随访门诊", "联诊",
    "社区", "健康驿站", "药店", "卫生院",
)
DERPARTMENT_WORDS = (
    "内科", "外科", "骨科", "儿科", "妇科", "产科", "眼科", "耳鼻喉", "口腔",
    "皮肤", "消化", "呼吸", "内分泌", "神内", "神经", "肾内", "血液", "风湿",
    "心内", "心血管", "精神", "心理", "全科", "营养", "职业病", "乳腺",
)
HOSPITAL_WORDS = ("医院", "卫生院", "诊所", "医务室", "社区卫生服务中心")
GENERIC_FIRST_PARTS = (
    "综合医院", "社区医院", "校医院", "儿童医院", "社区卫生服务中心", "医院",
)

HOME_WORDS = (
    "家里", "家中", "居家", "宿舍", "居民楼", "公寓", "出租屋", "卧室", "客厅",
    "厨房", "卫生间", "浴室", "餐桌", "阳台", "自家",
)
EXTREME_WORDS = (
    "高原", "雪山", "严寒", "寒潮", "低温", "潜水", "水下", "海域", "公开水域",
    "水域", "雷雨", "雷击", "雷电", "暴雨", "台风", "暴晒", "热浪", "洪水",
    "冰面", "海岛",
)
TRANSPORT_WORDS = (
    "地铁", "公交", "高铁", "火车", "飞机", "机场", "车站", "站台", "服务区",
    "高速", "车内", "车里", "后备箱", "船上", "旅途", "旅行", "交通",
)
OUTDOOR_WORDS = (
    "户外", "野外", "郊外", "步道", "公园", "河堤", "马拉松", "越野赛", "操场",
    "球场", "赛场", "训练", "健身房", "营地", "农田", "果园", "田间", "徒步",
    "山脊", "草地", "山里", "郊野", "游泳",
)
PUBLIC_WORDS = (
    "校园", "学校", "大学", "办公室", "公司", "餐厅", "夜市", "商场", "KTV",
    "网吧", "市场", "民宿", "工厂", "车间", "会议室", "街道", "路边", "码头",
    "校门", "小区", "店", "车站", "银行", "酒店", "车站",
)

TOX_LOCATION_WORDS = (
    "毒理", "中毒", "农药", "误服", "药物过量",
)
TOX_DIAGNOSIS_WORDS = (
    "急性中毒", "药物中毒", "农药中毒", "有机磷", "乌头", "附子", "草鱼胆",
    "砷中毒", "铅中毒", "汞中毒", "马钱子", "雷公藤", "曼陀罗", "百草枯",
    "甲醇", "乙二醇", "水杨酸", "高铁血红蛋白", "对乙酰氨基酚过量",
    "碳酸锂", "锂中毒", "秋水仙碱", "过量",
)

PEDS_WORDS = (
    "儿科", "儿童", "小儿", "新生儿", "婴儿", "幼儿", "月龄", "幼儿园",
)


@lru_cache(maxsize=1)
def load_taxonomy() -> Tuple[dict, Dict[str, dict]]:
    """读取 assets/scene_taxonomy.json，返回 (原始配置, scene_id -> scene 配置)。"""
    data = json.loads(TAXONOMY_PATH.read_text(encoding="utf-8"))
    scenes: Dict[str, dict] = {}
    for scene in data.get("scenes", []):
        zones = {zone["id"]: zone for zone in scene.get("zones", [])}
        scenes[scene["id"]] = {**scene, "zones_by_id": zones}
    return data, scenes


def _has(text: str, words: tuple) -> bool:
    return any(word in text for word in words)


def _location_part(scene_text: str) -> str:
    """从 '综合医院 · 妇科内分泌门诊' / '家里餐桌 · 午饭时间' 中抽取地点部分。"""
    text = (scene_text or "").strip()
    if not text:
        return ""
    parts = [p.strip() for p in text.split("·") if p.strip()]
    if len(parts) >= 2 and parts[0] in GENERIC_FIRST_PARTS:
        return " · ".join(parts[1:])
    return parts[0]


def _age_from_person(person: str) -> Optional[int]:
    text = person or ""
    m = re.search(r"(\d+)\s*岁", text)
    if m:
        return int(m.group(1))
    if re.search(r"\d+\s*(月龄|个月)", text) or "新生儿" in text:
        return 0
    return None


def _is_peds(person: str, loc: str) -> bool:
    if _has(loc, PEDS_WORDS):
        return True
    if _has(loc, ("医务室", "校医院", "学校")):
        return False
    age = _age_from_person(person)
    return age is not None and age <= 14


def _classify_setting(loc: str) -> str:
    if _has(loc, ("病房", "住院", "ICU", "重症监护", "手术室", "麻醉", "恢复室",
                  "产房", "观察室", "透析室", "病区", "住院部", "术后")):
        return "inpatient"
    if _has(loc, EMERGENCY_WORDS):
        return "emergency"
    if _has(loc, INPATIENT_WORDS):
        return "inpatient"
    if _has(loc, OUTPATIENT_WORDS) or _has(loc, HOSPITAL_WORDS) or _has(loc, DERPARTMENT_WORDS):
        return "outpatient"
    return "field"


def _classify_zone(setting: str, loc: str, diagnosis: str, peds: bool) -> str:
    text = loc or ""
    diag = diagnosis or ""

    if setting == "field":
        if _has(text, HOME_WORDS):
            return "field_home"
        if _has(text, EXTREME_WORDS):
            return "field_extreme"
        if _has(text, TRANSPORT_WORDS):
            return "field_transport"
        if _has(text, OUTDOOR_WORDS):
            return "field_outdoor"
        return "field_public"

    if setting == "inpatient":
        if "ICU" in text or "重症监护" in text:
            return "ward_icu"
        if _has(text, ("手术室", "麻醉", "恢复室", "介入室")):
            return "ward_or"
        if "透析" in text:
            return "ward_dialysis"
        if _has(text, ("产房", "产科", "妇科")):
            return "ward_obgyn"
        if peds or _has(text, ("儿科", "儿童")):
            return "ward_peds"
        if _has(text, ("肿瘤", "血液")):
            return "ward_oncology_heme"
        if _has(text, ("心内", "心血管", "CCU")):
            return "ward_cardio"
        if _has(text, ("神内", "神经", "外科", "骨科", "脊柱")):
            return "ward_neuro_surgery"
        return "ward_internal"

    if setting == "emergency":
        if "分诊" in text:
            return "er_triage"
        if _has(text, ("院前", "救护车", "急救车", "120")) or "120途中" in text:
            return "er_prehospital"
        specific_dept = _has(
            text,
            ("胸痛", "心内", "心血管", "卒中", "神内", "神经", "眼科", "耳鼻喉",
             "五官", "妇产", "产科", "妇科", "儿科", "儿童", "外科", "骨科",
             "创伤", "烧伤", "手外科", "脊柱"),
        )
        if _has(text, TOX_LOCATION_WORDS) or (
            not specific_dept and _has(diag, TOX_DIAGNOSIS_WORDS)
        ):
            return "er_toxicology"
        if _has(text, ("抢救", "复苏")):
            return "er_resus"
        if _has(text, ("胸痛", "心内", "心血管")):
            return "er_cardio"
        if _has(text, ("卒中", "神内", "神经")):
            return "er_stroke"
        if _has(text, ("眼科", "耳鼻喉", "五官")):
            return "er_ent_eye"
        if peds or _has(text, ("妇产", "产科", "妇科", "孕", "产后", "儿科", "儿童")):
            return "er_obgyn_peds"
        if "留观" in text:
            return "er_observation"
        if _has(text, ("外科", "骨科", "创伤", "烧伤", "手外科", "脊柱")):
            return "er_surgery"
        return "er_internal"

    # outpatient：先识别检查/用药/感染等明确地点，再按科室识别；
    # 体检中心置于科室之后，避免“妇科体检门诊”被误分到体检中心。
    if _has(text, ("影像", "放射", "检验", "内镜", "候诊", "CT", "MRI", "核磁", "心电")):
        return "opd_imaging"
    if _has(text, ("预防接种", "接种", "疫苗", "药房", "用药咨询", "药学")):
        return "opd_preventive"
    if _has(text, ("感染", "发热", "肠道门诊", "结核")):
        return "opd_infection"
    if _has(text, ("妇科", "产科", "计生", "生殖")):
        return "opd_gyne"
    if "乳腺" in text:
        return "opd_breast"
    if _has(text, ("眼科",)):
        return "opd_eye"
    if _has(text, ("耳鼻喉", "耳鼻咽喉")):
        return "opd_ent"
    if _has(text, ("口腔", "牙科")):
        return "opd_dental"
    if _has(text, ("皮肤", "性病")):
        return "opd_derm"
    if _has(text, ("心内", "心血管", "高血压", "抗凝", "心衰", "房颤")):
        return "opd_cardio"
    if _has(text, ("内分泌", "糖尿病", "甲状腺", "代谢")):
        return "opd_endocrine"
    if "营养" in text or "减重" in text:
        return "opd_nutrition"
    if _has(text, ("呼吸", "肺", "哮喘")):
        return "opd_resp"
    if _has(text, ("消化", "肝病", "胃肠", "肠道")):
        return "opd_digest"
    if _has(text, ("神内", "神经", "头痛", "眩晕")):
        return "opd_neuro"
    if _has(text, ("睡眠", "心理", "精神")):
        return "opd_psych"
    if _has(text, ("肾内", "肾病", "透析")):
        return "opd_renal"
    if "血液" in text:
        return "opd_heme"
    if _has(text, ("风湿", "免疫")):
        return "opd_rheum"
    if _has(text, ("外科", "骨科", "手外科", "脊柱", "移植")):
        return "opd_surgery"
    if peds:
        return "opd_peds"
    if _has(text, ("体检", "健康管理", "报告解读", "报告单", "体检中心", "体检咨询")):
        return "opd_checkup"
    if _has(text, ("全科", "社区", "校医院", "医务室")):
        return "opd_general"
    if "内科" in text:
        return "opd_internal"
    return "opd_general"


def classify_case(case: CaseData, scenes: Optional[Dict[str, dict]] = None) -> Tuple[str, str]:
    """返回 (scene_id, zone_id)。优先使用 case.scene_key / case.zone_key 精确指定。"""
    if scenes is None:
        _, scenes = load_taxonomy()

    explicit_scene = getattr(case, "scene_key", None)
    explicit_zone = getattr(case, "zone_key", None)
    if explicit_zone:
        for sid, spec in scenes.items():
            if explicit_zone in spec["zones_by_id"]:
                if not explicit_scene or explicit_scene == sid:
                    return sid, explicit_zone
    if explicit_scene in scenes:
        spec = scenes[explicit_scene]
        # 只指定了 scene_key 时，仍按地点自动落到该场景内最合适的区域。
        loc = _location_part(case.scene)
        peds = _is_peds(case.person, loc)
        zid = _classify_zone(explicit_scene, loc, case.debrief.diagnosis, peds)
        if zid in spec["zones_by_id"]:
            return explicit_scene, zid
        first_zone = next(iter(spec["zones_by_id"]), None)
        if first_zone:
            return explicit_scene, first_zone

    loc = _location_part(case.scene)
    setting = _classify_setting(loc)
    peds = _is_peds(case.person, loc)
    zone = _classify_zone(setting, loc, case.debrief.diagnosis, peds)

    # 兜底：极少数只写“综合医院”之类泛地点时，按门诊全科处理。
    if setting == "field" and not loc:
        setting, zone = "outpatient", "opd_general"
    return setting, zone


def merge_packs_into_scenes(packs: List[PackData]) -> List[PackData]:
    """把源题库中的病例按统一场景/区域归并成展示用 PackData（不修改源文件）。"""
    _, scenes = load_taxonomy()
    buckets: Dict[str, List[Tuple[PackData, CaseData]]] = {sid: [] for sid in scenes}
    for pack in packs:
        for case in pack.cases:
            sid, zid = classify_case(case, scenes)
            buckets[sid].append((pack, replace(case, zone=zid)))

    merged: List[PackData] = []
    ordered_ids = sorted(scenes, key=lambda sid: scenes[sid].get("order", 999))
    for sid in ordered_ids:
        entries = buckets.get(sid) or []
        if not entries:
            continue
        spec = scenes[sid]
        present_zones = {case.zone for _, case in entries}
        zones = [
            ZoneSpec(id=z["id"], name=z["name"])
            for z in spec.get("zones", [])
            if z["id"] in present_zones
        ]
        used_slots: Dict[str, int] = {}
        cases: List[CaseData] = []
        for _, case in entries:
            slot = case.slot_label
            if slot in used_slots:
                used_slots[slot] += 1
                slot = f"{slot}-{used_slots[slot]}"
            else:
                used_slots[slot] = 1
            cases.append(replace(case, slot_label=slot))
        difficulties = {case.difficulty for case in cases}
        difficulty = next(iter(difficulties)) if len(difficulties) == 1 else "mixed"
        merged.append(
            PackData(
                pack_id=f"scene_{sid}",
                title=spec.get("display_title") or spec.get("name", sid),
                subtitle=spec.get("subtitle", ""),
                difficulty=difficulty,
                shift_label=spec.get("shift_label", ""),
                zones=zones,
                cases=cases,
                source_path=TAXONOMY_PATH,
            )
        )
    return merged
