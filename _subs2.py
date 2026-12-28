import json, sys
sys.stdout.reconfigure(encoding='utf-8')
for fn in ['clinical_traps_medium','chronic_pharma_hard','hardcore_mimics_hard','hospital_lab_guide_medium','intl_classic_cases_medium','lifesaver_basics','er_surgical_tox_hard','extreme_environment_medium']:
    d = json.load(open(f'data/packs/{fn}.json', encoding='utf-8'))
    print(fn, '|', d['subtitle'])
