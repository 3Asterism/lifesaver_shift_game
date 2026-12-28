import json, sys
sys.stdout.reconfigure(encoding='utf-8')
for fn in ['clinical_traps_medium','hospital_lab_guide_medium','chronic_pharma_hard','er_surgical_tox_hard']:
    d = json.load(open(f'data/packs/{fn}.json', encoding='utf-8'))
    print('##', fn, len(d['cases']), '|', d['subtitle'])
    for c in d['cases'][-16:]:
        print(f"  {c['slot_label']:<6} {c['id']:<48} | {c['debrief']['diagnosis']}")
