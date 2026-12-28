# -*- coding: utf-8 -*-
"""检查源题库自动归并到“场景/区域”的结果（不修改任何数据）。

用法：
  python tools/scene_report.py
  python tools/scene_report.py --cases
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.models import discover_packs  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description="打印场景/区域归并结果")
    parser.add_argument("--cases", action="store_true", help="同时列出每个病例的归属")
    args = parser.parse_args()

    packs = discover_packs(ROOT / "data" / "packs")
    total = sum(len(p.cases) for p in packs)
    print(f"场景数：{len(packs)}   病例总数：{total}")
    for p in packs:
        by_diff = {"easy": 0, "medium": 0, "hard": 0}
        for c in p.cases:
            if c.difficulty in by_diff:
                by_diff[c.difficulty] += 1
        print(
            f"\n## {p.title}  {len(p.cases)} 题 / {len(p.zones)} 区域"
            f"（简单 {by_diff['easy']} / 中等 {by_diff['medium']} / 困难 {by_diff['hard']}）"
        )
        for z in p.zones:
            zone_cases = [c for c in p.cases if c.zone == z.id]
            print(f"  - {z.name}  ({len(zone_cases)})")
            if args.cases:
                for c in zone_cases:
                    print(f"      {c.slot_label:8s} {c.id:42s} {c.scene}")


if __name__ == "__main__":
    main()
