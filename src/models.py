"""数据模型与可扩展题库加载器（全面对接 SeverityEngine 解耦接口）。"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

from .severity_engine import OutcomeSpec, SeverityEngine, SeveritySnapshot, TierSpec

DIFFICULTY_META = {
    "easy": ("🟢 简单", "#10B981", "#ECFDF5", "#065F46"),
    "medium": ("🟡 中等", "#F59E0B", "#FFFBEB", "#92400E"),
    "hard": ("🔴 困难", "#EF4444", "#FEF2F2", "#991B1B"),
    # 玩家可选“全难度混合”抽题：easy + medium + hard 全量病例混在一起抽。
    "all": ("🎲 混合难度", "#0F766E", "#ECFDF5", "#065F46"),
    # 合并后的展示场景可能同时包含多个难度的病例。
    "mixed": ("🏥 综合场景", "#0F766E", "#ECFDF5", "#065F46"),
}


@dataclass
class Clue:
    label: str
    detail: str
    score_delta: int = 0
    target_severity_key: Optional[str] = None
    red_flags: List[str] = field(default_factory=list)
    expression_override: Optional[int] = None
    bgm_override: Optional[str] = None
    outcome: Optional[str] = None  # 例如 "poor_prognosis"（非即刻死亡的不可逆预后不良）
    prognosis_summary: str = ""    # 触发 outcome 时的简明不可逆转归说明


@dataclass
class Choice:
    text: str
    grade: str  # "best" | "suboptimal" | "fatal"
    score_delta: int
    feedback: str
    new_status: str
    new_summary: str
    target_severity_key: Optional[str] = None
    red_flags: List[str] = field(default_factory=list)
    expression_override: Optional[int] = None
    bgm_override: Optional[str] = None
    outcome: Optional[str] = None  # 例如 "poor_prognosis"（非即刻死亡的不可逆预后不良）
    prognosis_summary: str = ""    # 触发 outcome 时的简明不可逆转归说明


@dataclass
class Stage:
    prompt: str
    choices: List[Choice]
    clues: List[Clue] = field(default_factory=list)
    evolution_text: str = ""
    vitals: str = ""
    illustration: str = ""
    time_advance_min: int = 8


@dataclass
class Debrief:
    diagnosis: str
    tagline: str
    myth_buster: str
    call_120_script: str
    guideline_ref: str


@dataclass
class CaseData:
    id: str
    slot_label: str
    zone: str
    difficulty: str
    time_str: str
    scene: str
    person: str
    opening_quote: str
    soup_surface: str
    background_story: str
    initial_vitals: str
    illustration: str
    initial_score: Optional[int]
    initial_severity_key: Optional[str]
    initial_red_flags: List[str]
    initial_title: str
    initial_summary: str
    clues: List[Clue]
    stages: List[Stage]
    debrief: Debrief
    # 可选：为未来题库提供精确的场景/区域归属覆盖（见 assets/scene_taxonomy.json）。
    scene_key: Optional[str] = None
    zone_key: Optional[str] = None


@dataclass
class ZoneSpec:
    id: str
    name: str


@dataclass
class PackData:
    pack_id: str
    title: str
    subtitle: str
    difficulty: str
    shift_label: str
    zones: List[ZoneSpec]
    cases: List[CaseData]
    source_path: Path


@dataclass
class CaseRuntimeState:
    unlocked: bool = False
    completed: bool = False
    deceased: bool = False
    death_time: str = ""
    death_reason: str = ""
    death_avoid_action: str = ""
    poor_prognosis: bool = False
    outcome_key: Optional[str] = None
    prognosis_time: str = ""
    prognosis_summary: str = ""
    prognosis_reason: str = ""
    prognosis_avoid_action: str = ""
    score: int = 0
    title: str = ""
    summary: str = ""
    status_badge: str = "待来电"
    revealed_clues: List[str] = field(default_factory=list)
    active_red_flags: List[str] = field(default_factory=list)
    expression_override: Optional[int] = None
    bgm_override: Optional[str] = None
    outcome: Optional[str] = None  # 例如 "poor_prognosis"（非即刻死亡的不可逆预后不良）
    prognosis_summary: str = ""    # 触发 outcome 时的简明不可逆转归说明
    choice_orders: List[List[int]] = field(default_factory=list)
    stage_index: int = 0
    stage_history: List[dict] = field(default_factory=list)
    fatal_mistakes: int = 0
    suboptimal_mistakes: int = 0
    perfect_choices: int = 0

    def is_perfect_resolution(self, stage_count: int) -> bool:
        """是否属于“完美化解”：存活、未预后不良，且所有阶段都选了 best。"""
        return (
            self.completed
            and not self.deceased
            and not self.poor_prognosis
            and self.fatal_mistakes == 0
            and self.suboptimal_mistakes == 0
            and self.perfect_choices == stage_count
        )

    def display_score(self, stage_count: int) -> int:
        """终局展示用危险度：非完美存活至少落入高难度警示档。

        这里只影响卡片底色、表情、横幅和 BGM，不改真实 ``score`` 与战报数字。
        这样即使末阶段只扣了少量分数，也不会在“次优脱险”或“带险脱险”
        的同时继续显示绿色“平稳可控”与平静 BGM。
        """
        if self.completed and not self.deceased and not self.poor_prognosis:
            if self.fatal_mistakes > 0:
                return min(self.score, -80)
            if not self.is_perfect_resolution(stage_count):
                return min(self.score, -46)
        return self.score


def load_pack(path: Path) -> PackData:
    raw = json.loads(path.read_text(encoding="utf-8"))
    pack_diff = raw.get("difficulty", "easy")
    zones = [ZoneSpec(id=z["id"], name=z["name"]) for z in raw["zones"]]
    cases: List[CaseData] = []
    for c in raw["cases"]:
        clues = [
            Clue(
                label=cl["label"],
                detail=cl["detail"],
                score_delta=int(cl.get("score_delta", 0)),
                target_severity_key=cl.get("target_severity_key"),
                red_flags=list(cl.get("red_flags", [])),
                expression_override=cl.get("expression_override"),
                bgm_override=cl.get("bgm_override"),
            )
            for cl in c["clues"]
        ]
        stages = []
        for st in c["stages"]:
            st_clues = [
                Clue(
                    label=cl["label"],
                    detail=cl["detail"],
                    score_delta=int(cl.get("score_delta", 0)),
                    target_severity_key=cl.get("target_severity_key"),
                    red_flags=list(cl.get("red_flags", [])),
                    expression_override=cl.get("expression_override"),
                    bgm_override=cl.get("bgm_override"),
                )
                for cl in st.get("clues", [])
            ]
            choices = [
                Choice(
                    text=ch["text"],
                    grade=ch["grade"],
                    score_delta=int(ch.get("score_delta", 0)),
                    feedback=ch["feedback"],
                    new_status=ch["new_status"],
                    new_summary=ch["new_summary"],
                    target_severity_key=ch.get("target_severity_key"),
                    red_flags=list(ch.get("red_flags", [])),
                    expression_override=ch.get("expression_override"),
                    bgm_override=ch.get("bgm_override"),
                    outcome=ch.get("outcome"),
                    prognosis_summary=ch.get("prognosis_summary", ""),
                )
                for ch in st["choices"]
            ]
            stages.append(
                Stage(
                    prompt=st["prompt"],
                    choices=choices,
                    clues=st_clues,
                    evolution_text=st.get("evolution_text", ""),
                    vitals=st.get("vitals", ""),
                    illustration=st.get("illustration", ""),
                    time_advance_min=int(st.get("time_advance_min", 8)),
                )
            )
        d = c["debrief"]
        debrief = Debrief(
            diagnosis=d["diagnosis"],
            tagline=d["tagline"],
            myth_buster=d["myth_buster"],
            call_120_script=d["call_120_script"],
            guideline_ref=d["guideline_ref"],
        )
        cases.append(
            CaseData(
                id=c["id"],
                slot_label=c["slot_label"],
                zone=c["zone"],
                difficulty=c.get("difficulty", pack_diff),
                time_str=c["time_str"],
                scene=c["scene"],
                person=c["person"],
                opening_quote=c["opening_quote"],
                soup_surface=c["soup_surface"],
                background_story=c.get("background_story", ""),
                initial_vitals=c.get("initial_vitals", ""),
                illustration=c.get("illustration", ""),
                initial_score=int(c["initial_score"]) if c.get("initial_score") is not None else None,
                initial_severity_key=c.get("initial_severity_key"),
                initial_red_flags=list(c.get("initial_red_flags", [])),
                initial_title=c["initial_title"],
                initial_summary=c["initial_summary"],
                clues=clues,
                stages=stages,
                debrief=debrief,
                scene_key=c.get("scene_key"),
                zone_key=c.get("zone_key"),
            )
        )
    return PackData(
        pack_id=raw["pack_id"],
        title=raw["title"],
        subtitle=raw["subtitle"],
        difficulty=pack_diff,
        shift_label=raw["shift_label"],
        zones=zones,
        cases=cases,
        source_path=path,
    )


def discover_packs(packs_dir: Path, aggregate_scenes: bool = True) -> List[PackData]:
    """扫描 data/packs/*.json，加载源题库并按统一场景/区域归并。

    - 源题库文件格式保持完全兼容；只读加载，不改变 data/packs/ 内容。
    - 归并后下拉框只展示少量真实场景，看板区域使用 assets/scene_taxonomy.json 中的真实科室/地点。
    - aggregate_scenes=False 可回退为原始专题包列表，用于调试或兼容旧行为。
    """
    order = {"easy": 0, "medium": 1, "hard": 2}
    packs: List[PackData] = []
    if not packs_dir.exists():
        return packs
    for p in sorted(packs_dir.glob("*.json")):
        try:
            packs.append(load_pack(p))
        except Exception as exc:
            print(f"[WARN] Skip invalid pack {p.name}: {exc}")
    if aggregate_scenes:
        try:
            from .scene_taxonomy import merge_packs_into_scenes

            merged = merge_packs_into_scenes(packs)
            if merged:
                return merged
        except Exception as exc:
            print(f"[WARN] Scene aggregation failed, falling back to raw packs: {exc}")
    packs.sort(key=lambda pk: (order.get(pk.difficulty, 9), pk.title))
    return packs


__all__ = [
    "DIFFICULTY_META",
    "OutcomeSpec",
    "SeverityEngine",
    "SeveritySnapshot",
    "TierSpec",
    "Clue",
    "Choice",
    "Stage",
    "Debrief",
    "CaseData",
    "ZoneSpec",
    "PackData",
    "CaseRuntimeState",
    "load_pack",
    "discover_packs",
]
