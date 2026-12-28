import json, sys
sys.stdout.reconfigure(encoding='utf-8')
d = json.load(open('data/packs/clinical_traps_medium.json', encoding='utf-8'))
for c in d['cases']:
    if c['id'] in ('med_acei_angioedema','med_gout_vs_septic_arthritis'):
        print(json.dumps(c, ensure_ascii=False, indent=2))
        print('='*60)
