"""
解耦的严重度评估与音画映射引擎（SeverityEngine）。

设计目标：
- 将“病例严重度计算”与“UI 渲染 / 音频播放”彻底解耦。
- 支持外部题库或第三方 Agent 通过以下任一方式对接：
  1) 数值分值 score (-100..0) + score_delta
  2) 语义严重度标签 severity_key (如 "misleading_red_flag", "critical", "moribund")
  3) 临床红旗体征触发器 red_flags (如 ["airway_compromise", "shock"])
  4) 可选单点覆写 expression_override (1..32) 或 bgm_override
"""
from __future__ import annotations

import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Union


@dataclass(frozen=True)
class TierSpec:
    tier: int
    key: str
    name: str
    min_score: int
    max_score: int
    card_bg: str
    card_fg: str
    badge_bg: str
    badge_fg: str
    bgm: str
    expr_min: int
    expr_max: int


@dataclass(frozen=True)
class OutcomeSpec:
    """独立终局演出规格（如 poor_prognosis 预后不良），与 1..32 线性分值光谱解耦。"""
    key: str
    name: str
    badge_text: str
    score_display: str
    card_bg: str
    card_fg: str
    badge_bg: str
    badge_fg: str
    expression_rel_path: str
    bgm: str


@dataclass(frozen=True)
class SeveritySnapshot:
    """引擎输出的标准化音画表现快照，供 UI 与 AudioEngine 直接消费。"""
    score: int
    tier: TierSpec
    expression_index: int
    expression_path: Path
    bgm_rel_path: str
    active_red_flags: List[str]
    outcome: Optional[OutcomeSpec] = None
    score_display: str = ""


class SeverityEngine:
    """无状态、配置驱动的严重度接口引擎。"""

    def __init__(self, assets_dir: Path):
        self.assets_dir = assets_dir
        tiers_cfg = json.loads((assets_dir / "tiers.json").read_text(encoding="utf-8"))
        self.debrief_bgm: str = tiers_cfg["debrief_bgm"]
        self.expression_count: int = int(tiers_cfg.get("expression_count", 32))
        self.expression_bgm: Dict[int, Union[str, List[str]]] = {
            int(k): ([str(x) for x in v] if isinstance(v, list) else str(v))
            for k, v in tiers_cfg.get("expression_bgm", {}).items()
        }
        self.tiers: List[TierSpec] = [
            TierSpec(
                tier=t["tier"],
                key=t.get("key", f"tier_{t['tier']}"),
                name=t["name"],
                min_score=int(t["min_score"]),
                max_score=int(t["max_score"]),
                card_bg=t["card_bg"],
                card_fg=t["card_fg"],
                badge_bg=t["badge_bg"],
                badge_fg=t["badge_fg"],
                bgm=t["bgm"],
                expr_min=int(t["expr_range"][0]),
                expr_max=int(t["expr_range"][1]),
            )
            for t in tiers_cfg["tiers"]
        ]
        self._tiers_by_key: Dict[str, TierSpec] = {t.key: t for t in self.tiers}
        self.outcomes: Dict[str, OutcomeSpec] = {
            k: OutcomeSpec(
                key=k,
                name=str(v["name"]),
                badge_text=str(v.get("badge_text", v["name"])),
                score_display=str(v.get("score_display", "?")),
                card_bg=str(v["card_bg"]),
                card_fg=str(v["card_fg"]),
                badge_bg=str(v["badge_bg"]),
                badge_fg=str(v["badge_fg"]),
                expression_rel_path=str(v["expression"]),
                bgm=str(v["bgm"]),
            )
            for k, v in tiers_cfg.get("outcomes", {}).items()
        }

        rules_path = assets_dir / "severity_rules.json"
        if rules_path.exists():
            rules = json.loads(rules_path.read_text(encoding="utf-8"))
            self.severity_presets: Dict[str, int] = rules.get("severity_presets", {})
            self.red_flag_floors: Dict[str, dict] = rules.get("red_flag_floors", {})
        else:
            self.severity_presets = {}
            self.red_flag_floors = {}

    @staticmethod
    def clamp_score(score: int) -> int:
        return max(-100, min(0, int(score)))

    def resolve_initial_score(
        self,
        initial_score: Optional[int] = None,
        severity_key: Optional[str] = None,
        red_flags: Optional[Iterable[str]] = None,
    ) -> int:
        """解析病例初始严重度：支持 score / severity_key / red_flags 任意组合。"""
        if initial_score is not None:
            score = self.clamp_score(initial_score)
        elif severity_key and severity_key in self.severity_presets:
            score = self.clamp_score(self.severity_presets[severity_key])
        else:
            score = -25
        return self._apply_red_flag_floors(score, red_flags or [])

    def apply_event(
        self,
        current_score: int,
        score_delta: int = 0,
        target_severity_key: Optional[str] = None,
        new_red_flags: Optional[Iterable[str]] = None,
        allow_recovery: bool = False,
    ) -> int:
        """
        响应一次线索揭晓或玩家决策，计算新严重度。
        - 若提供 target_severity_key，则直接锚定到该语义档位（若未开启 allow_recovery，不会意外回暖）。
        - 否则按 current_score + score_delta 更新，并受临床红旗地板约束。
        """
        if target_severity_key and target_severity_key in self.severity_presets:
            preset = self.severity_presets[target_severity_key]
            score = preset if allow_recovery else min(current_score, preset)
        else:
            score = current_score + int(score_delta)
        score = self.clamp_score(score)
        if not allow_recovery and new_red_flags:
            score = self._apply_red_flag_floors(score, new_red_flags)
        return score

    def _apply_red_flag_floors(self, score: int, red_flags: Iterable[str]) -> int:
        for rf in red_flags:
            rule = self.red_flag_floors.get(rf)
            if rule and "max_allowed_score" in rule:
                score = min(score, int(rule["max_allowed_score"]))
        return self.clamp_score(score)

    def get_tier(self, score: int) -> TierSpec:
        s = self.clamp_score(score)
        for t in self.tiers:
            if t.min_score <= s <= t.max_score:
                return t
        return self.tiers[-1]

    def get_expression_index(self, score: int) -> int:
        """按 10 档精确区间线性插值映射到 1..32 级表情，精准对齐原作者光谱。"""
        s = self.clamp_score(score)
        tier = self.get_tier(s)
        if tier.expr_min == tier.expr_max or tier.max_score == tier.min_score:
            return tier.expr_min
        # 分数越低（越负），表情越靠右（越恐怖）
        progress = (tier.max_score - s) / float(tier.max_score - tier.min_score)
        idx = tier.expr_min + int(round(progress * (tier.expr_max - tier.expr_min)))
        return max(1, min(self.expression_count, idx))

    def get_expression_path(self, expr_index: int) -> Path:
        idx = max(1, min(self.expression_count, int(expr_index)))
        return self.assets_dir / "expressions" / f"tier_{idx:02d}.png"

    def pick_bgm_for_expression(self, expr_index: int, fallback: str = "") -> str:
        """获取指定表情对应的 BGM；若配置了多首曲目池（如 -100 死亡双曲），则随机抽取一首。"""
        entry = self.expression_bgm.get(int(expr_index))
        if isinstance(entry, list):
            return random.choice(entry) if entry else fallback
        return entry if entry else fallback

    def get_outcome(self, outcome_key: Optional[str]) -> Optional[OutcomeSpec]:
        if not outcome_key:
            return None
        return self.outcomes.get(outcome_key)

    def evaluate(
        self,
        score: int,
        active_red_flags: Optional[List[str]] = None,
        expression_override: Optional[int] = None,
        bgm_override: Optional[str] = None,
        outcome_key: Optional[str] = None,
    ) -> SeveritySnapshot:
        """对外统一评估接口：输入状态，输出标准化的 UI/Audio 快照。"""
        s = self.clamp_score(score)
        tier = self.get_tier(s)
        outcome = self.get_outcome(outcome_key)
        if outcome is not None:
            return SeveritySnapshot(
                score=s,
                tier=tier,
                expression_index=0,
                expression_path=self.assets_dir / outcome.expression_rel_path,
                bgm_rel_path=bgm_override or outcome.bgm,
                active_red_flags=list(active_red_flags or []),
                outcome=outcome,
                score_display=outcome.score_display,
            )
        expr_idx = expression_override if expression_override is not None else self.get_expression_index(s)
        expr_idx = max(1, min(self.expression_count, int(expr_idx)))
        if bgm_override:
            bgm = bgm_override
        else:
            entry = self.expression_bgm.get(expr_idx)
            if isinstance(entry, list):
                bgm = entry[0] if entry else tier.bgm
            else:
                bgm = entry if entry else tier.bgm
        return SeveritySnapshot(
            score=s,
            tier=tier,
            expression_index=expr_idx,
            expression_path=self.get_expression_path(expr_idx),
            bgm_rel_path=bgm,
            active_red_flags=list(active_red_flags or []),
            outcome=None,
            score_display=str(s),
        )
