import json, urllib.parse, urllib.request, sys, time
sys.stdout.reconfigure(encoding='utf-8')
def q(term):
    u = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&retmax=3&retmode=json&sort=relevance&term=" + urllib.parse.quote(term)
    ids = json.load(urllib.request.urlopen(u, timeout=25))["esearchresult"]["idlist"]
    if not ids:
        print("  NO RESULT:", term); return
    s = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=pubmed&retmode=json&id=" + ",".join(ids)
    d = json.load(urllib.request.urlopen(s, timeout=25))["result"]
    for i in ids:
        x = d[i]
        print(f"  {x.get('pubdate')} | {x.get('title')} | {x.get('source')} {x.get('volume')}:{x.get('pages')} | PMID {i}")
for term in [
    "European Society of Gastrointestinal Endoscopy guidelines removal of foreign bodies upper gastrointestinal tract adults 2016",
    "2018 ESC Guidelines for the diagnosis and management of syncope",
    "Diagnosis and Treatment of Adults with Community-acquired Pneumonia ATS IDSA 2019",
    "2015 ESC Guidelines for the diagnosis and management of pericardial diseases",
    "Funder Management of Primary Aldosteronism Endocrine Society Clinical Practice Guideline 2016",
    "Nieman Treatment of Cushing's Syndrome Endocrine Society Clinical Practice Guideline 2015",
    "Standards of Care in Diabetes 2025 Diagnosis and Classification of Diabetes",
    "Tessler ACR Thyroid Imaging Reporting and Data System TI-RADS 2017",
    "2023 ESC Guidelines for the management of endocarditis",
    "Jonklaas Guidelines for the Treatment of Hypothyroidism American Thyroid Association 2014",
    "EULAR recommendations management rheumatoid arthritis synthetic biological DMARDs 2022 update",
    "Bartalena 2018 European Thyroid Association Guidelines Management of Amiodarone-Associated Thyroid Dysfunction",
    "Yen Thwaites Tetanus Lancet 2019",
    "metoclopramide acute dystonia review treatment diphenhydramine",
    "tetanus Current recommendations for treatment of tetanus during humanitarian emergencies WHO",
    "Chinese expert consensus methotrexate rheumatic diseases 2018",
    "肺结核诊断 WS 288-2017",
]:
    print("===", term)
    try: q(term)
    except Exception as e: print("  ERR", e)
    time.sleep(0.4)
