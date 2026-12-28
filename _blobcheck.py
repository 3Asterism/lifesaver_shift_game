import sys
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, '.')
from _staging_cases import CASES
for pack, cases in CASES.items():
    for c in cases:
        blob = ' '.join(str(v) for v in [c.get('soup_surface',''), c.get('background_story',''), c.get('initial_vitals','')])
        if '无发热' in blob or '不高' in blob:
            print(c['id'], '::', [s for s in [blob] if '无发热' in s][0][:120])
# print all case IDs and pack(s)
print('--- ids ---')
for pack, cases in CASES.items():
    for c in cases:
        print(pack, c['id'])
# check target fatal
for pack, cases in CASES.items():
    for c in cases:
        for st in c['stages']:
            for ch in st['choices']:
                if ch.get('target_severity_key') == 'fatal':
                    print('FATAL TARGET', c['id'])
