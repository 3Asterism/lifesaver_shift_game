import json, sys
sys.stdout.reconfigure(encoding='utf-8')
for fn in ['clinical_traps_medium','hospital_lab_guide_medium','intl_classic_cases_medium','lifesaver_basics']:
    d = json.load(open(f'data/packs/{fn}.json', encoding='utf-8'))
    print('##', fn, len(d['cases']), '|', d['subtitle'])
    for c in d['cases'][-6:]:
        print('  ', c['slot_label'], c['id'], '|', c['debrief']['diagnosis'])
