import json, glob, os, sys
sys.stdout.reconfigure(encoding='utf-8')
for p in sorted(glob.glob('data/packs/*.json')):
    d = json.load(open(p, encoding='utf-8'))
    print(os.path.basename(p), '|', d['subtitle'])
