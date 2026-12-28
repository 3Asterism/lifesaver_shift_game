# -*- coding: utf-8 -*-
"""将暂存病例安全追加到既有题库；不覆盖并发写入，不重复追加。"""
import copy
import hashlib
import json
import os
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from _staging_cases import CASES


def next_labels(labels, n):
    pat = re.compile(r"^([^\d]*)(\d+)([^\d]*)$")
    parsed = []
    for lab in labels:
        m = pat.match(lab)
        if m:
            parsed.append(m.groups())
    if not parsed:
        raise SystemExit("cannot parse slot labels")
    # 以数字部分最长的标签为准，保留其前缀/后缀/位宽
    parsed.sort(key=lambda g: len(g[1]), reverse=True)
    prefix, digits, suffix = parsed[0]
    mx = max(int(g[1]) for g in parsed if g[0] == prefix and g[2] == suffix)
    width = len(digits)
    out = []
    for i in range(1, n + 1):
        out.append(f"{prefix}{str(mx + i).zfill(width)}{suffix}")
    return out


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def main():
    changed_any = False
    for pack_name, staged in CASES.items():
        path = ROOT / "data" / "packs" / pack_name
        raw = path.read_bytes()
        h0 = sha(raw)
        pack = json.loads(raw.decode("utf-8"))
        old_cases = copy.deepcopy(pack["cases"])
        old_ids = {c["id"] for c in old_cases}
        old_dx = {c["debrief"]["diagnosis"] for c in old_cases}
        to_add = []
        for c in staged:
            if c["id"] in old_ids:
                print(f"[SKIP existing id] {pack_name} :: {c['id']}")
                continue
            to_add.append(c)
        if not to_add:
            print(f"[no-op] {pack_name}")
            continue
        labels = next_labels([c["slot_label"] for c in old_cases], len(to_add))
        for c, lab in zip(to_add, labels):
            if c["debrief"]["diagnosis"] in old_dx:
                print(f"[WARN same diagnosis text] {pack_name} :: {c['id']} :: {c['debrief']['diagnosis']}")
            c = copy.deepcopy(c)
            c["slot_label"] = lab
            pack["cases"].append(c)
        # 更新副标题中第一个数字为实际题量
        subtitle = pack.get("subtitle", "")
        new_subtitle = re.sub(r"\d+", str(len(pack["cases"])), subtitle, count=1)
        pack["subtitle"] = new_subtitle
        out = json.dumps(pack, ensure_ascii=False, indent=2)
        data = out.replace("\n", "\r\n").encode("utf-8")
        tmp = path.with_suffix(path.suffix + ".tmp_merge")
        tmp.write_bytes(data)
        # 再次核对源文件没有被并发修改
        if sha(path.read_bytes()) != h0:
            tmp.unlink(missing_ok=True)
            raise SystemExit(f"[ABORT] {pack_name} was modified concurrently; nothing written")
        os.replace(tmp, path)
        after = json.loads(path.read_text(encoding="utf-8"))
        assert after["cases"][: len(old_cases)] == old_cases, "existing cases changed unexpectedly"
        added_labels = [c["slot_label"] for c in after["cases"][len(old_cases):]]
        print(f"[OK] {pack_name}: +{len(to_add)} => {len(after['cases'])} cases; labels={added_labels}; subtitle={new_subtitle}")
        changed_any = True
    if not changed_any:
        print("nothing to do")


if __name__ == "__main__":
    main()
