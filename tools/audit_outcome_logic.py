# -*- coding: utf-8 -*-
"""只读审计：按现行游戏规则模拟题库所有病例，检查选项等级与实际终局是否一致。"""
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.models import load_pack
from src.severity_engine import SeverityEngine

sev = SeverityEngine(ROOT / "assets")
PACK_DIR = ROOT / "data" / "packs"


def apply_choice(case, score, flags, ch):
    is_good = ch.grade == "best"
    if not is_good:
        for rf in ch.red_flags:
            if rf not in flags:
                flags.append(rf)
    score = sev.apply_event(
        current_score=score,
        score_delta=ch.score_delta,
        target_severity_key=ch.target_severity_key,
        new_red_flags=ch.red_flags,
        allow_recovery=is_good,
    )
    triggers_death = (ch.target_severity_key == "fatal") or (score <= -100)
    outcome_spec = None if triggers_death else sev.get_outcome(ch.outcome)
    if triggers_death:
        return score, "deceased", ("target_fatal" if ch.target_severity_key == "fatal" else "score<=-100")
    if outcome_spec is not None:
        return score, "poor_prognosis", f"outcome={ch.outcome}"
    return score, None, None


def simulate(case, picks):
    score = sev.resolve_initial_score(
        initial_score=case.initial_score,
        severity_key=case.initial_severity_key,
        red_flags=case.initial_red_flags,
    )
    flags = list(case.initial_red_flags)
    for si, stage in enumerate(case.stages):
        idx = picks[si]
        ch = stage.choices[idx]
        score, status, cause = apply_choice(case, score, flags, ch)
        if status is not None:
            return {"status": status, "score": score, "stage": si, "cause": cause}
    return {"status": "completed", "score": score, "stage": None, "cause": None}


grade_counts = Counter()
stage_counts = Counter()
problems = []
fatal_not_terminal = []
subopt_survive = []
subopt_death = []
subopt_poor = []
best_bad = []
all_best_bad = []
subopt_misleading = []
fatal_misleading = []
total_cases = 0
total_stages = 0
total_choices = 0
cases_with_subopt_survive = set()
cases_with_fatal_not_terminal = set()

for path in sorted(PACK_DIR.glob("*.json")):
    pack = load_pack(path)
    for case in pack.cases:
        total_cases += 1
        n = len(case.stages)
        stage_counts[n] += 1
        baseline = [next((i for i, ch in enumerate(st.choices) if ch.grade == "best"), None) for st in case.stages]
        for si, stage in enumerate(case.stages):
            total_stages += 1
            if baseline[si] is None:
                problems.append(f"{path.name} / {case.id} 第{si+1}阶段缺少 best 选项")
        for si, st in enumerate(case.stages):
            for ci, ch in enumerate(st.choices):
                total_choices += 1
                grade_counts[ch.grade] += 1
                if ch.grade not in ("best", "suboptimal", "fatal"):
                    problems.append(f"{path.name} / {case.id} 第{si+1}阶段[{ci}] 非法 grade={ch.grade!r}")
                if ch.grade == "best" and (ch.target_severity_key == "fatal" or ch.outcome):
                    best_bad.append(f"{path.name} / {case.id} 第{si+1}阶段[{ci}] best 却配置 fatal/outcome: {ch.text[:40]}")
                if any(x is None for x in baseline):
                    continue
                # 标准路径：此前全 best，本步选该选项，其后全 best
                picks = list(baseline)
                picks[si] = ci
                res = simulate(case, picks)
                direct_picks = picks
                direct_score = sev.resolve_initial_score(
                    initial_score=case.initial_score,
                    severity_key=case.initial_severity_key,
                    red_flags=case.initial_red_flags,
                )
                direct_flags = list(case.initial_red_flags)
                direct_status = None
                direct_cause = None
                for k in range(si + 1):
                    direct_score, direct_status, direct_cause = apply_choice(
                        case, direct_score, direct_flags, case.stages[k].choices[direct_picks[k]]
                    )
                    if direct_status is not None:
                        break
                label = f"{path.name} / {case.id} 第{si+1}阶段[{ci}] grade={ch.grade} delta={ch.score_delta:+d}"
                if ch.grade == "best":
                    if res["status"] != "completed":
                        all_best_bad.append(
                            f"{path.name} / {case.id}: 全 best 路径未正常存活完成 -> {res['status']} @第{res['stage']+1}步 ({res['cause']})"
                        )
                elif ch.grade == "fatal":
                    if direct_status is None:
                        fatal_not_terminal.append(
                            f"{label} 未直接触发死亡/预后不良 (target={ch.target_severity_key}, outcome={ch.outcome}); 后续全 best -> {res['status']} score={res['score']}; text={ch.text[:50]}"
                        )
                        cases_with_fatal_not_terminal.add((path.name, case.id))
                    if res["status"] == "completed":
                        pass
                elif ch.grade == "suboptimal":
                    if direct_status == "deceased":
                        subopt_death.append(
                            f"{label} 直接死亡 ({direct_cause}) score={direct_score}; text={ch.text[:50]}"
                        )
                    elif direct_status == "poor_prognosis":
                        subopt_poor.append(
                            f"{label} 直接预后不良 ({direct_cause}) score={direct_score}; text={ch.text[:50]}"
                        )
                    elif res["status"] == "completed":
                        subopt_survive.append(
                            f"{label} 存活完成 score={res['score']}; text={ch.text[:50]}"
                        )
                        cases_with_subopt_survive.add((path.name, case.id))
                    elif res["status"] == "deceased":
                        subopt_death.append(
                            f"{label} 后续全 best 仍死亡 ({res['cause']} @第{res['stage']+1}步) score={res['score']}; text={ch.text[:50]}"
                        )
                    else:
                        subopt_poor.append(
                            f"{label} 后续全 best 仍预后不良 ({res['cause']} @第{res['stage']+1}步) score={res['score']}; text={ch.text[:50]}"
                        )
                    # 文案抽查：次优选项的 new_summary/new_status 是否写成已平稳/已脱险
                    blob = f"{ch.new_status}｜{ch.new_summary}｜{ch.feedback}"
                    for word in ("已平稳脱险", "已顺利出院", "已康复", "完全脱险", "已安全"):
                        if word in blob:
                            subopt_misleading.append(f"{label} 文案含“{word}”: {ch.new_status}｜{ch.new_summary}")
                            break

print("=== 总量 ===")
print("题库文件:", len(list(PACK_DIR.glob('*.json'))), "病例:", total_cases, "阶段:", total_stages, "选项:", total_choices)
print("阶段数分布:", dict(sorted(stage_counts.items())))
print("grade 分布:", dict(grade_counts))
print()
print("=== 结构性问题 ===")
print("缺少 best / 非法 grade / best 配置终局:", len(problems) + len(best_bad))
for line in problems + best_bad:
    print("  -", line)
print("全 best 路径不能正常存活完成的病例:", len(all_best_bad))
for line in all_best_bad:
    print("  -", line)
print()
print("=== fatal 选项未直接触发终局（兜底为“带险脱险”）===")
print("选项数:", len(fatal_not_terminal), "涉及病例:", len(cases_with_fatal_not_terminal))
for line in fatal_not_terminal:
    print("  -", line)
print()
print("=== suboptimal 选项结果（此前全 best、后续全 best）===")
print("次优后存活完成:", len(subopt_survive), "涉及病例:", len(cases_with_subopt_survive))
print("次优后直接或后续死亡:", len(subopt_death))
for line in subopt_death:
    print("  -", line)
print("次优后直接或后续预后不良:", len(subopt_poor))
for line in subopt_poor:
    print("  -", line)
print()
print("=== 文案抽查（次优选项的 new_status/new_summary/feedback 宣称已脱险）===")
print("命中:", len(subopt_misleading))
for line in subopt_misleading:
    print("  -", line)
