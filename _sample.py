import json, sys
sys.stdout.reconfigure(encoding='utf-8')
d = json.load(open('data/packs/hospital_lab_guide_medium.json', encoding='utf-8'))
print(json.dumps(d['cases'][2], ensure_ascii=False, indent=2))
print('='*80)
d2 = json.load(open('data/packs/chronic_pharma_hard.json', encoding='utf-8'))
print(json.dumps(d2['cases'][3], ensure_ascii=False, indent=2))
