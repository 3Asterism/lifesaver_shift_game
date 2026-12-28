import sys, re
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, '.')
from _staging_cases import CASES
bad = ['直接','立刻','马上','坚决','绝对','千万','必须','严禁','首选','铁律','禁忌','救命','送命','要命','千万别','火速','第一时间']
for pack, cases in CASES.items():
    for c in cases:
        for si, st in enumerate(c['stages']):
            for ch in st['choices']:
                hits = [w for w in bad if w in ch['text']]
                if hits:
                    print(f"{pack} | {c['id']} | stage{si+1} | {ch['grade']} | {hits} | {ch['text']}")
