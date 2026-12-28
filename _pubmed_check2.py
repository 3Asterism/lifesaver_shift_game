import json, urllib.parse, urllib.request, sys, time
sys.stdout.reconfigure(encoding='utf-8')
def q(term, n=5):
    u = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&retmax=%d&retmode=json&sort=relevance&term=" % n + urllib.parse.quote(term)
    ids = json.load(urllib.request.urlopen(u, timeout=30))["esearchresult"]["idlist"]
    if not ids:
        print("  NO RESULT:", term); return
    s = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=pubmed&retmode=json&id=" + ",".join(ids)
    d = json.load(urllib.request.urlopen(s, timeout=30))["result"]
    for i in ids:
        x = d[i]
        print(f"  {x.get('pubdate')} | {x.get('title')} | {x.get('source')} {x.get('volume')}:{x.get('pages')} | PMID {i}")
for term in [
    "metoclopramide induced acute dystonia",
    "drug-induced acute dystonia treatment anticholinergic",
    "acute dystonic reaction emergency department review",
    "Brignole 2018 ESC Guidelines syncope Eur Heart J",
    "Adler 2015 ESC Guidelines pericardial diseases",
    "Metlay 2019 community acquired pneumonia guideline",
    "Tetanus WHO position paper 2017",
    "Current recommendations for treatment of tetanus during humanitarian emergencies",
    "WS 288-2017 pulmonary tuberculosis diagnosis China",
    "Chinese guidelines prevention treatment pulmonary tuberculosis 2024",
    "2018 ESC Guidelines syncope Eur Heart J 39 1883",
    "2015 ESC pericardial diseases Eur Heart J 36 2921",
]:
    print("===", term)
    try: q(term)
    except Exception as e: print("  ERR", e)
    time.sleep(0.5)
