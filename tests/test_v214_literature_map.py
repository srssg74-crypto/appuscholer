"""Version 214: literature map of the student's own library (year, citations, closeness, country; filters; table)."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from harness import new_page, sync_playwright, BASE

OUT = os.path.join(os.path.dirname(__file__), 'out'); os.makedirs(OUT, exist_ok=True)
fails = []
def check(name, ok, extra=''):
    print(('PASS ' if ok else 'FAIL ') + name, '' if ok else extra)
    if not ok: fails.append(name)

LIB = [
 {"cid":"a","author":"Sharma, A.; Rao, B.","year":"2015","title":"Exam anxiety among hostel students","source":"J One","doi":"10.1000/a","scr":{"st":"included"},"dir":"more"},
 {"cid":"b","author":"Lee, C.","year":"2019","title":"Sleep quality in adolescents","source":"J Two","doi":"10.1000/b","scr":{"st":"included"},"mp_read":"2026-12-01"},
 {"cid":"c","author":"Khan, D.","year":"2023","title":"Anxiety and sleep in Indian colleges <img src=x onerror=window.__xss=1>","source":"J Three","doi":"10.1000/c","scr":{"st":"toread"}},
 {"cid":"d","author":"Old, E.","year":"2001","title":"An excluded paper","source":"J Four","doi":"10.1000/d","scr":{"st":"excluded","rd":"2","why":"wrong population"}},
 {"cid":"e","author":"NoDoi, F.","year":"2020","title":"Report without a DOI","source":"","doi":"","scr":{"st":"toread"}},
]
def work(i, y, c, cc, refs, title=None):
    w = {"id":"https://openalex.org/"+i, "publication_year":y, "cited_by_count":c, "referenced_works":["https://openalex.org/"+r for r in refs],
         "authorships":[{"countries":[cc],"institutions":[],"author":{"display_name":"Some Author"}}], "abstract_inverted_index":{"Exam":[0],"stress":[1]}}
    return w
W = {"10.1000/a":work("W1",2015,120,"IN",["W9"]), "10.1000/b":work("W2",2019,40,"GB",["W9","W1"]),
     "10.1000/c":work("W3",2023,2,"IN",["W9","W1","W2"]), "10.1000/d":work("W4",2001,900,"US",[])}
for d,w in W.items(): w["doi"]="https://doi.org/"+d
MISSING = dict(work("W9",1998,5000,"US",[]), display_name="A classic on test anxiety", doi="https://doi.org/10.1000/z", primary_location={"source":{"display_name":"Classic Journal"}})
sent = []
def oa(route):
    u = route.request.url; sent.append(u)
    rows = [MISSING] if 'openalex_id' in u else [w for d,w in W.items() if d.replace('/','%2F') in u]
    route.fulfill(status=200, content_type='application/json', body=json.dumps({"results":rows}))

def run(p, vp, tag, hi=False):
    errs = []
    b, pg = new_page(p, errs, vp)
    pg.goto(BASE)
    pg.route('https://api.openalex.org/**', oa)
    pg.wait_for_timeout(600)
    if hi: pg.evaluate("()=>{if(getLang()!=='hi')toggleLang()}")
    pg.evaluate("l=>{citSaveLib(l);const o=studyGet();o.idea={topic:'Exam anxiety and sleep in hostel students'};o.logs={matrix:[{cid:'a',design:'Cross-sectional',sample:'rural college students',stance:'Supports'},{cid:'b',design:'Cohort',sample:'school pupils'}],search:[{date:'2026-12-01',db:'PubMed',q:'exam anxiety AND sleep',hits:'40',kept:'5'}]};studySet(o);lmOpen()}", LIB)
    pg.wait_for_selector('#lmDlg')
    check(tag+' nothing sent before the student asks', not sent, sent)
    check(tag+' excluded paper hidden by default', pg.locator('#lmBody .lm-dot[data-k="d"]').count()==0)
    pg.click('#lmDlg [data-lm="fetch"]'); pg.wait_for_function("()=>!LM_BUSY")
    check(tag+' only DOIs and ids go out', sent and all(re.search(r'filter=(doi|openalex_id):', u) and 'search=' not in u and 'hostel' not in u for u in sent), sent)
    miss = pg.locator('#lmBody button.lm-miss')
    check(tag+' missing paper shown dashed', miss.count()==1, miss.count())
    check(tag+' paper without DOI listed apart', pg.locator('#lmBody .lm-row .lm-dot[data-k="e"]').count()==1)
    xa = pg.locator('#lmBody [data-k="a"]').bounding_box(); xc = pg.locator('#lmBody [data-k="c"]').bounding_box()
    check(tag+' year runs left to right, citations upward', xa['x']<xc['x'] and xa['y']<xc['y'], (xa,xc))
    pg.locator('#lmBody [data-k="c"]').click()
    card = pg.inner_text('#lmCard')
    check(tag+' card says why it is close', 'anxiety' in card and 'sleep' in card, card)
    check(tag+' stored title is text, not markup', pg.evaluate("()=>!window.__xss && !document.querySelector('#lmDlg img')"))
    pg.locator('#lmDlg #lmLinks').check()
    check(tag+' links drawn', pg.locator('#lmBody .lm-link').count()>=5, pg.locator('#lmBody .lm-link').count())
    pg.screenshot(path=os.path.join(OUT,'v214_%s_year.png'%tag))
    pg.click('#lmDlg [data-k="close"]')
    check(tag+' closeness arranges by topic words', pg.locator('#lmKeys').count()==1 and pg.locator('#lmBody .lm-plot .lm-dot').count()>=4)
    pg.fill('#lmKeys','sleep')
    check(tag+' edited topic words are used and kept', pg.evaluate("()=>lmPapers().filter(p=>p.hit.length).map(p=>p.k).sort().join()")=='b,c')
    pg.click('#lmDlg [data-k="cites"]')
    first = pg.locator('#lmBody .lm-bar .lm-dot').first.get_attribute('data-k')
    check(tag+' citations view sorted, most first', first=='m:W9', first)
    pg.click('#lmDlg [data-k="area"]')
    body = pg.inner_text('#lmBody')
    check(tag+' country view groups papers', ('भारत' if hi else 'India') in body and pg.locator('#lmBody .lm-row').count()>=3, body)
    pg.click('#lmDlg [data-k="table"]')
    check(tag+' table view', pg.locator('#lmBody table tbody tr').count()==5, pg.locator('#lmBody table tbody tr').count())
    pg.click('#lmFilters summary')
    pg.select_option('#lmDlg [data-f="design"]','cohort')
    check(tag+' design filter', pg.locator('#lmBody tbody tr').count()==1)
    pg.select_option('#lmDlg [data-f="design"]','')
    pg.fill('#lmDlg [data-f="sample"]','rural')
    check(tag+' sample filter', pg.locator('#lmBody tbody tr').count()==1)
    pg.fill('#lmDlg [data-f="sample"]',''); pg.fill('#lmDlg [data-f="from"]','2016')
    check(tag+' year filter', pg.locator('#lmBody tbody tr').count()==3, pg.locator('#lmBody tbody tr').count())
    pg.fill('#lmDlg [data-f="from"]','')
    pg.click('#lmDlg [data-k="map"]'); pg.click('#lmDlg [data-k="year"]')
    pg.select_option('#lmColour','dir')
    check(tag+' colour by finding has a mark, not colour alone', pg.locator('#lmBody [data-k="a"]').inner_text()=='↑')
    pg.locator('#lmBody button.lm-miss').click(); pg.click('#lmCard [data-lm="add"]')
    check(tag+' missing paper added to To read', pg.evaluate("()=>citGetLib().filter(d=>d.doi==='10.1000/z'&&d.scr.st==='toread').length")==1 and pg.locator('#lmBody button.lm-miss').count()==0)
    pg.click('#lmChoice summary')
    t = pg.inner_text('#lmChoice')
    check(tag+' choice sheet shows the search and reason box', 'exam anxiety AND sleep' in t and 'wrong population' in t and pg.input_value('#lmWhy')=='', t)
    pg.fill('#lmWhy','I kept studies on students.')
    check(tag+' reasons saved on the device', pg.evaluate("()=>lmGet().why")=='I kept studies on students.')
    sw = pg.evaluate("()=>[document.getElementById('lmDlg').scrollWidth, innerWidth]")
    check(tag+' no sideways scroll', sw[0]<=sw[1]+1, sw)
    pg.click('#lmDlg [data-k="close"]'); pg.screenshot(path=os.path.join(OUT,'v214_%s_close.png'%tag), full_page=True)
    pg.keyboard.press('Escape')
    check(tag+' Escape closes', pg.locator('#lmDlg').count()==0)
    check(tag+' no page errors', not errs, errs)

with sync_playwright() as p:
    for vp, tag, hi in [({'width':1366,'height':800},'laptop',False), ({'width':390,'height':800},'phone',True)]:
        sent.clear(); run(p, vp, tag, hi)
print('FAILURES:', len(fails)); sys.exit(1 if fails else 0)
