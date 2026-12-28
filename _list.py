import json, glob, os, sys
sys.stdout.reconfigure(encoding='utf-8')
for p in sorted(glob.glob('data/packs/*.json')):
    d = json.load(open(p, encoding='utf-8'))
    print('##', os.path.basename(p), '|', len(d['cases']), 'cases')
    for c in d['cases']:
        print(f"  {c['slot_label']:<6} {c['id']:<46} | {c['debrief']['diagnosis']}")
