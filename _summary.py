import json, glob, os, sys
sys.stdout.reconfigure(encoding='utf-8')
for p in sorted(glob.glob('data/packs/*.json')):
    d = json.load(open(p, encoding='utf-8'))
    print('='*100)
    print(os.path.basename(p), '|', d['difficulty'], '|', d['title'])
    print('shift:', d.get('shift_label'), '| zones:', [(z['id'], z['name']) for z in d['zones']])
    for c in d['cases']:
        st = c.get('stages', [])
        print(f"  {c['slot_label']:>4} {c['id']:<40} zone={c['zone']:<22} time={c['time_str']:<11} stages={len(st)} clues={len(c.get('clues',[]))+sum(len(s.get('clues',[])) for s in st)}")
        print(f"       person={c['person']} | title={c['initial_title']}")
        print(f"       dx={c['debrief']['diagnosis']}")
