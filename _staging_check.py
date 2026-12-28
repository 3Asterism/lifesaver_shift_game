# -*- coding: utf-8 -*-
import json, copy, sys, tempfile
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
import validate_pack
from _staging_cases import CASES

TMP = ROOT / "_staging_tmp"
TMP.mkdir(exist_ok=True)

for pack_name, cases in CASES.items():
    pack_path = ROOT / "data" / "packs" / pack_name
    pack = json.loads(pack_path.read_text(encoding="utf-8"))
    existing_ids = {c["id"] for c in pack["cases"]}
    existing_slots = {c["slot_label"] for c in pack["cases"]}
    print("=" * 90)
    print(pack_name, "current cases:", len(pack["cases"]), "| staged:", len(cases))
    for c in cases:
        if c["id"] in existing_ids:
            print("  [DUP ID]", c["id"])
        if c["slot_label"] in existing_slots:
            print("  [DUP SLOT]", c["slot_label"])
        if c["zone"] not in {z["id"] for z in pack["zones"]}:
            print("  [BAD ZONE]", c["id"], c["zone"])
        print(f"  {c['slot_label']:<5} {c['id']}")
        for si, st in enumerate(c["stages"]):
            lens = [len(ch["text"]) for ch in st["choices"]]
            grades = [ch["grade"] for ch in st["choices"]]
            best_l = max([l for l, g in zip(lens, grades) if g == "best"], default=0)
            wrong_l = [l for l, g in zip(lens, grades) if g != "best"]
            ratio_all = max(lens) / min(lens) if min(lens) else 0
            ratio_best = best_l / max(wrong_l) if wrong_l else 0
            flag = ""
            if ratio_all < 0.85 or ratio_all > 1.25:
                flag += " MAX/MIN!"
            if best_l > max(wrong_l) * 1.25:
                flag += " BEST>WRONG*1.25!"
            print(f"      stage{si+1} len={lens} ratio_all={ratio_all:.2f} best/maxwrong={ratio_best:.2f}{flag}")
            for ch in st["choices"]:
                if "！" in ch["text"] or "!" in ch["text"] or "【" in ch["text"]:
                    print("        [PUNCT]", ch["text"])
                if ch["grade"] != "best":
                    for wp in validate_pack.WEAK_PHRASES:
                        if wp in ch["text"]:
                            print("        [WEAK]", wp, "|", ch["text"])
                            break
    tmp_pack = copy.deepcopy({k: v for k, v in pack.items() if k != "cases"})
    tmp_pack["cases"] = cases
    tmp_file = TMP / pack_name
    tmp_file.write_text(json.dumps(tmp_pack, ensure_ascii=False, indent=2), encoding="utf-8")
    errs, warns = validate_pack.validate_pack(tmp_file, show_warnings=True)
    if errs:
        print("  [VALIDATOR ERRORS]")
        for e in errs:
            print("   -", e)
    print(f"  validator warnings: {len(warns)}")

