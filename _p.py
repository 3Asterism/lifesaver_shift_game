import json, sys
sys.stdout.reconfigure(encoding='utf-8')
d = json.load(open('data/packs/pediatric_adolescent_medium.json', encoding='utf-8'))
print(d['subtitle'])
print(len(d['cases']))
